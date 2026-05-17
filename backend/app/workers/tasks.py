"""
Celery Background Tasks — VogueVector
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Tasks:
  scrape_and_cache   — scrape a query and store result in Redis
  prewarm_trending   — pre-cache common/trending searches
"""
import asyncio
import sys
from loguru import logger

from app.workers.celery_worker import celery_app


def _run_async(coro):
    """Run an async coroutine from a Celery (sync) task context."""
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="scrape_and_cache", bind=True, max_retries=2)
def scrape_and_cache_task(self, query: str):
    """Scrape query results and cache them in Redis for 20 minutes."""
    logger.info(f"[Celery] Starting scrape for: '{query}'")
    try:
        from app.services.scrapers.orchestrator import run_all_scrapers
        from app.services.cache_service import redis_cache

        async def _run():
            results = await run_all_scrapers(query)
            if results:
                await redis_cache.set_cached_search(query.lower(), results, expire=1200)
                logger.info(f"[Celery] Cached {len(results)} products for '{query}'")
            return results

        results = _run_async(_run())
        return {"status": "success", "query": query, "results_found": len(results)}

    except Exception as exc:
        logger.error(f"[Celery] scrape_and_cache failed for '{query}': {exc}")
        raise self.retry(exc=exc, countdown=30)


@celery_app.task(name="prewarm_trending")
def prewarm_trending_task():
    """
    Pre-warm the cache for common / trending fashion searches.
    Run this on a Celery beat schedule (e.g. every 25 minutes) so that
    frequent queries always get a near-instant cached response.
    """
    trending_queries = [
        # Footwear
        "Nike shoes", "Adidas sneakers", "Puma running shoes",
        # Clothing
        "men shirts", "women kurta", "jackets", "jeans men",
        # Accessories & watches
        "smart watches", "leather handbag",
        # Electronics
        "phones under 20000",
    ]

    async def _check_and_warm(query: str):
        from app.services.cache_service import redis_cache
        from app.services.scrapers.orchestrator import run_all_scrapers

        existing = await redis_cache.get_cached_search(query.lower())
        if existing:
            logger.info(f"[Prewarm] Already cached: '{query}'")
            return

        logger.info(f"[Prewarm] Warming cache for: '{query}'")
        results = await run_all_scrapers(query)
        if results:
            await redis_cache.set_cached_search(query.lower(), results, expire=1800)  # 30-min TTL
            logger.info(f"[Prewarm] ✓ '{query}' — {len(results)} products cached")

    for q in trending_queries:
        try:
            _run_async(_check_and_warm(q))
        except Exception as e:
            logger.warning(f"[Prewarm] Failed for '{q}': {e}")

    return {"status": "prewarm_complete", "queries": len(trending_queries)}


# ─────────────────────────────────────────────────────────────────────────────
# Phase 2: Periodic Re-Scraper (every 8 hours)
# ─────────────────────────────────────────────────────────────────────────────

@celery_app.task(name="rescrape_stale_products", bind=True, max_retries=1)
def rescrape_stale_products_task(self):
    """
    Every 8 hours:
    1. Find products last updated > 7 hours ago.
    2. Re-scrape them using the orchestrator.
    3. Append new price entries if price changed > 0.5%.
    4. Track failures; mark stale=True after 3 consecutive failures.
    Batch size: 10 products per run to avoid overloading scrapers.
    """
    logger.info("[Rescraper] Starting stale product rescrape run")
    BATCH_SIZE = 10
    STALE_THRESHOLD_HOURS = 7
    PRICE_CHANGE_THRESHOLD = 0.005  # 0.5%

    async def _run():
        from datetime import datetime, timezone, timedelta
        from app.core.database import get_db
        from app.services.scrapers.orchestrator import run_all_scrapers
        from app.services.cache_service import redis_cache

        db = await get_db()
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=STALE_THRESHOLD_HOURS)).isoformat()
        thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

        cursor = db.products.find(
            {"updated_at": {"$lt": cutoff, "$gt": thirty_days_ago}, "stale": {"$ne": True}},
            {"title": 1, "current_price": 1, "scrape_failures": 1, "updated_at": 1},
        ).sort("updated_at", 1).limit(BATCH_SIZE)

        products = await cursor.to_list(length=BATCH_SIZE)
        logger.info(f"[Rescraper] Found {len(products)} stale products to rescrape")
        refreshed = 0

        for prod in products:
            title = prod.get("title", "")
            if not title:
                continue
            try:
                results = await run_all_scrapers(title)
                now = datetime.now(timezone.utc).isoformat()

                if not results:
                    # Increment failure counter
                    failures = (prod.get("scrape_failures") or 0) + 1
                    update = {"$set": {"scrape_failures": failures, "updated_at": now}}
                    if failures >= 3:
                        update["$set"]["stale"] = True
                        logger.warning(f"[Rescraper] Marking stale after 3 failures: '{title}'")
                    await db.products.update_one({"_id": prod["_id"]}, update)
                    continue

                # Take cheapest result as the new price signal
                best = min(results, key=lambda x: x.get("price", 999999))
                new_price = best.get("price", 0)
                old_price = prod.get("current_price", 0) or 0

                price_changed = old_price > 0 and abs(new_price - old_price) / old_price > PRICE_CHANGE_THRESHOLD

                update_doc = {
                    "$set": {
                        "current_price": new_price,
                        "updated_at": now,
                        "scrape_failures": 0,
                        "stale": False,
                    }
                }
                if price_changed:
                    update_doc["$push"] = {
                        "price_history": {
                            "price": new_price,
                            "platform": best.get("platform", "Unknown"),
                            "scraped_at": now,
                        }
                    }
                    logger.info(f"[Rescraper] Price change for '{title}': ₹{old_price} → ₹{new_price}")

                await db.products.update_one({"_id": prod["_id"]}, update_doc)

                # Invalidate Redis cache for this query
                try:
                    await redis_cache.delete_cached_search(title.lower())
                except Exception:
                    pass

                refreshed += 1

            except Exception as e:
                logger.error(f"[Rescraper] Failed for '{title}': {e}")

        logger.info(f"[Rescraper] Completed: {refreshed}/{len(products)} refreshed")
        return refreshed

    try:
        count = _run_async(_run())
        return {"status": "ok", "refreshed": count}
    except Exception as exc:
        logger.error(f"[Rescraper] Task error: {exc}")
        raise self.retry(exc=exc, countdown=120)


# ─────────────────────────────────────────────────────────────────────────────
# Phase 2: Price Alert Checker (every hour)
# ─────────────────────────────────────────────────────────────────────────────

@celery_app.task(name="check_price_alerts", bind=True, max_retries=1)
def check_price_alerts_task(self):
    """
    Every hour:
    1. Fetch all active alerts from MongoDB.
    2. For each alert, get the product's current price.
    3. If current_price <= target_price, send email + deactivate alert.
    """
    logger.info("[AlertChecker] Starting price alert check")

    async def _run():
        from datetime import datetime, timezone
        from app.core.database import get_db

        db = await get_db()
        cursor = db.price_alerts.find({"is_active": True}).limit(200)
        alerts = await cursor.to_list(length=200)
        logger.info(f"[AlertChecker] Checking {len(alerts)} active alerts")
        triggered = 0

        for alert in alerts:
            try:
                # Get current product price from DB
                from bson import ObjectId
                try:
                    prod = await db.products.find_one(
                        {"_id": ObjectId(alert["product_id"])},
                        {"current_price": 1, "title": 1, "product_url": 1},
                    )
                except Exception:
                    prod = None

                current_price = (prod or {}).get("current_price") or alert.get("current_price", 0)
                target_price  = alert.get("target_price", 0)

                if current_price > 0 and current_price <= target_price:
                    # Send notification email
                    _send_alert_email(
                        to_email=alert["user_email"],
                        product_title=alert.get("product_title", ""),
                        current_price=current_price,
                        target_price=target_price,
                        product_link=alert.get("product_link", ""),
                        platform=alert.get("platform", ""),
                    )

                    # Deactivate the alert
                    now = datetime.now(timezone.utc).isoformat()
                    await db.price_alerts.update_one(
                        {"_id": alert["_id"]},
                        {"$set": {"is_active": False, "last_triggered_at": now}},
                    )
                    logger.info(
                        f"[AlertChecker] Triggered: {alert['user_email']} — "
                        f"'{alert.get('product_title', '')}' @ ₹{current_price}"
                    )
                    triggered += 1

            except Exception as e:
                logger.error(f"[AlertChecker] Error for alert {alert.get('_id')}: {e}")

        logger.info(f"[AlertChecker] Done. {triggered} alerts triggered.")
        return triggered

    try:
        count = _run_async(_run())
        return {"status": "ok", "triggered": count}
    except Exception as exc:
        logger.error(f"[AlertChecker] Task error: {exc}")
        raise self.retry(exc=exc, countdown=60)


def _send_alert_email(to_email: str, product_title: str, current_price: float,
                      target_price: float, product_link: str, platform: str):
    """
    Send a price-drop notification email.
    Uses SendGrid if SENDGRID_API_KEY is set; otherwise logs the event.
    """
    import os
    api_key = os.getenv("SENDGRID_API_KEY", "")
    drop_pct = round((target_price - current_price) / target_price * 100, 1) if target_price > 0 else 0

    subject  = f"🔔 Price Drop! {product_title[:60]} is now ₹{int(current_price):,}"
    html_body = f"""
    <html><body style="font-family:Inter,sans-serif;background:#0F0F13;color:#E2E8F0;padding:32px">
      <div style="max-width:560px;margin:auto;background:#1A1A24;border-radius:16px;overflow:hidden">
        <div style="background:linear-gradient(135deg,#7c3aed,#2563eb);padding:24px 32px">
          <h1 style="margin:0;font-size:20px;color:#fff">🎯 VogueVector Price Alert</h1>
        </div>
        <div style="padding:32px">
          <p style="color:#a78bfa;font-size:14px;margin:0 0 8px">PRICE DROP DETECTED</p>
          <h2 style="margin:0 0 16px;font-size:18px;color:#fff">{product_title}</h2>
          <div style="display:flex;gap:16px;margin-bottom:24px">
            <div style="background:#0F0F13;border-radius:12px;padding:16px;flex:1;text-align:center">
              <div style="color:#6b7280;font-size:12px;margin-bottom:4px">Current Price</div>
              <div style="color:#10b981;font-size:28px;font-weight:900">₹{int(current_price):,}</div>
            </div>
            <div style="background:#0F0F13;border-radius:12px;padding:16px;flex:1;text-align:center">
              <div style="color:#6b7280;font-size:12px;margin-bottom:4px">Your Target</div>
              <div style="color:#e2e8f0;font-size:28px;font-weight:900">₹{int(target_price):,}</div>
            </div>
          </div>
          <p style="color:#6b7280;font-size:13px">That's <strong style="color:#10b981">{drop_pct}% below your target</strong> on {platform}.</p>
          <a href="{product_link}" style="display:block;text-align:center;background:linear-gradient(135deg,#7c3aed,#2563eb);color:#fff;padding:14px 32px;border-radius:12px;text-decoration:none;font-weight:700;font-size:16px;margin-top:24px">Buy Now →</a>
          <p style="color:#374151;font-size:11px;text-align:center;margin-top:24px">VogueVector · This alert has been auto-disabled after triggering.</p>
        </div>
      </div>
    </body></html>
    """

    if api_key:
        try:
            import sendgrid
            from sendgrid.helpers.mail import Mail
            sg = sendgrid.SendGridAPIClient(api_key=api_key)
            message = Mail(
                from_email="alerts@voguevector.com",
                to_emails=to_email,
                subject=subject,
                html_content=html_body,
            )
            sg.send(message)
            logger.info(f"[Email] Sent alert to {to_email}")
        except Exception as e:
            logger.error(f"[Email] SendGrid error: {e}")
    else:
        logger.info(
            f"[Email/DRY-RUN] Would email {to_email}: '{product_title}' "
            f"₹{current_price} (target ₹{target_price})"
        )
