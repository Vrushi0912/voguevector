"""
Orchestrator — runs all 5 scrapers in parallel via ProcessPoolExecutor,
applies query-relevance filtering, deduplicates, computes AI scores,
persists to MongoDB, returns top 20.

OUTPUT SCHEMA (each product dict):
─────────────────────────────────────
{
  title, brand, category, image, platform,
  price, originalPrice, discount, rating, reviews,
  aiScore, product_link,
  prices_by_platform: { Amazon: {price, url, discount}, ... },
  price_history: [ {price, platform, scraped_at}, ... ],
  title_normalized
}
Field names are frontend-friendly (camelCase where the UI expects it).

PERFORMANCE OPTIMISATIONS (v2):
- Timeout per scraper reduced to 30 s (was 75 s)
- Scrapers run in parallel; slow ones are dropped gracefully
- bulkWrite replaces per-doc update_one (10–50× faster MongoDB writes)
- Per-scraper timing logged for diagnostics
- Cache miss logged with full latency breakdown
"""
import asyncio
import hashlib
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor, TimeoutError as FuturesTimeout
from datetime import datetime, timezone
from typing import Dict, List
from loguru import logger
from app.services.query_optimizer import (
    optimize_query,
    build_retry_queries,
    merge_and_rank,
)

# ── ProcessPoolExecutor (module-level singleton, spawned once) ────────────────
_EXECUTOR = ProcessPoolExecutor(max_workers=5)

# ── Platform config ───────────────────────────────────────────────────────────
# Add / remove platform keys here to enable or disable scrapers globally.
# Available keys: "amazon", "flipkart", "myntra", "meesho", "ajio"
ENABLED_PLATFORMS = ["amazon", "flipkart"]

# ── Per-scraper timeout ───────────────────────────────────────────────────────
SCRAPER_TIMEOUT_SECS = 30          # Hard cap per scraper (was 75 s)
MIN_PRODUCTS_EARLY_EXIT = 12       # If we already have this many valid products,
                                    # don't wait for remaining slow scrapers

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def normalize_title(title: str) -> str:
    """
    Normalize for dedup key. Keep enough detail to avoid over-merging.
    - Lowercase
    - Remove non-alphanumeric (except spaces)
    - Remove common noise words
    - Collapse whitespace
    - Truncate to 80 chars (longer = fewer false merges)
    """
    t = title.lower().strip()
    t = re.sub(r"[^a-z0-9\s]", "", t)
    
    # Remove common noise words that break deduplication across platforms
    noise_words = [r"\bfor men\b", r"\bfor women\b", r"\bmens\b", r"\bwomens\b", 
                   r"\bmen\b", r"\bwomen\b", r"\bbuy\b", r"\bonline\b", r"\bshoes\b", 
                   r"\bsneakers\b", r"\bapparel\b"]
    for noise in noise_words:
        t = re.sub(noise, "", t)
        
    t = re.sub(r"\s+", " ", t).strip()
    return t[:80]


def make_dedup_key(product: dict) -> str:
    """
    Create a dedup key from normalized title.
    Products with very short titles (< 8 chars) get a URL hash suffix
    to prevent over-merging (e.g. "Nike" from Amazon merging 15 products).
    """
    norm = normalize_title(product.get("title", ""))
    brand = (product.get("brand", "") or "").lower().strip()

    # Short titles are too generic — add URL hash to disambiguate
    if len(norm) < 15:
        url = product.get("product_link", "") or ""
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        return f"{norm}|{brand}|{url_hash}"

    return f"{norm}|{brand}"


def compute_ai_score(product: dict) -> int:
    """
    AI Score = (discount × 0.4) + (rating × 10 × 0.35) + (review_norm × 0.25) + Brand Bonus
    review_norm = min(review_count / 1000, 1.0) × 100
    Clamped 0–100.
    """
    discount     = product.get("discount", 0) or product.get("discount_percent", 0) or 0
    rating       = product.get("rating", 0) or 0
    review_count = product.get("reviews", 0) or product.get("review_count", 0) or 0
    review_norm  = min(review_count / 1000.0, 1.0) * 100
    raw = (discount * 0.4) + (rating * 10 * 0.35) + (review_norm * 0.25)

    # Brand quality ranking bonus
    brand = (product.get("brand", "") or "").lower()
    premium_brands = {"nike", "adidas", "puma", "levi's", "zara", "h&m", "under armour", "reebok", "mango", "guess", "tommy hilfiger", "calvin klein"}
    good_brands = {"roadster", "hrx", "wrogn", "jack & jones", "only", "vero moda", "biba", "w"}
    if brand in premium_brands:
        raw += 15
    elif brand in good_brands:
        raw += 8

    return max(0, min(100, round(raw)))


def to_frontend_dict(raw: dict) -> dict:
    """Convert raw scraper dict → frontend-friendly field names."""
    return {
        "title":         raw.get("title", ""),
        "brand":         raw.get("brand", ""),
        "platform":      raw.get("platform", ""),
        "price":         raw.get("current_price", 0),
        "originalPrice": raw.get("original_price", 0),
        "discount":      raw.get("discount_percent", 0),
        "rating":        raw.get("rating", 0),
        "reviews":       raw.get("review_count", 0),
        "image":         raw.get("image_url", ""),
        "product_link":  raw.get("product_url", ""),
        "category":      (raw.get("category") or "").strip().lower(),
        "scraped_at":    raw.get("scraped_at", datetime.now(timezone.utc).isoformat()),
        "inStock":       raw.get("in_stock", True),
        "deliveryDays":  raw.get("delivery_days", 99),
        "hasCoupon":     raw.get("has_coupon", False),
        "couponCode":    raw.get("coupon_code", ""),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Query Relevance Filter
# ─────────────────────────────────────────────────────────────────────────────

def is_relevant(product: dict, query: str) -> bool:
    """
    Check if product title is relevant to the search query.
    At least ONE query word (length >= 3) must appear in the title.
    This filters out completely irrelevant cross-platform results.
    """
    if not query or not product.get("title"):
        return True  # No filter if no query

    query_words = [w.lower() for w in query.split() if len(w) >= 3]
    if not query_words:
        return True  # Short query words → skip filtering

    title_lower = product.get("title", "").lower()
    brand_lower = (product.get("brand", "") or "").lower()
    combined = f"{title_lower} {brand_lower}"

    # At least one query keyword must be in title or brand
    return any(word in combined for word in query_words)


# ─────────────────────────────────────────────────────────────────────────────
# Deduplication
# ─────────────────────────────────────────────────────────────────────────────

def deduplicate_products(products: list) -> list:
    """
    Merge products by dedup key. When two products match:
    - Keep cheapest price as primary
    - Merge prices_by_platform
    - Append to price_history
    - Keep best rating/reviews
    """
    merged: Dict[str, dict] = {}

    for p in products:
        key = make_dedup_key(p)
        platform = p.get("platform", "Unknown")
        price_info = {
            "price":    p.get("price", 0),
            "url":      p.get("product_link", ""),
            "discount": p.get("discount", 0),
        }

        if key not in merged:
            p["title_normalized"]   = normalize_title(p.get("title", ""))
            p["prices_by_platform"] = {platform: price_info}
            p["price_history"]      = [{
                "price":      p.get("price", 0),
                "platform":   platform,
                "scraped_at": p.get("scraped_at", datetime.now(timezone.utc).isoformat()),
            }]
            p["aiScore"] = compute_ai_score(p)
            merged[key]  = p
        else:
            existing = merged[key]
            existing["prices_by_platform"][platform] = price_info
            existing["price_history"].append({
                "price":      p.get("price", 0),
                "platform":   platform,
                "scraped_at": p.get("scraped_at", datetime.now(timezone.utc).isoformat()),
            })
            # Cheapest platform becomes the primary display
            if p.get("price", float("inf")) < existing.get("price", float("inf")):
                existing["price"]         = p["price"]
                existing["originalPrice"]  = p.get("originalPrice", existing.get("originalPrice"))
                existing["discount"]      = p.get("discount", existing.get("discount"))
                existing["product_link"]  = p["product_link"]
                existing["platform"]      = platform
                existing["image"]         = p.get("image", existing.get("image"))
            # Best rating / reviews
            if p.get("rating", 0) > existing.get("rating", 0):
                existing["rating"] = p["rating"]
            if p.get("reviews", 0) > existing.get("reviews", 0):
                existing["reviews"] = p["reviews"]
            existing["aiScore"] = compute_ai_score(existing)

    return list(merged.values())


# ─────────────────────────────────────────────────────────────────────────────
# MongoDB Persistence — bulkWrite for speed
# ─────────────────────────────────────────────────────────────────────────────

async def persist_to_mongo(products: list) -> None:
    """
    Persist products using bulkWrite (10–50× faster than individual update_one
    calls at the cost of a tiny batch overhead).
    """
    if not products:
        return
    try:
        from pymongo import UpdateOne
        from app.core.database import get_db
        db = await get_db()
        collection = db.products
        now = datetime.now(timezone.utc).isoformat()

        ops = []
        for p in products:
            title_norm = p.get("title_normalized", "")
            brand      = (p.get("brand", "") or "").lower().strip()
            if not title_norm:
                continue
            price_entry = {
                "price":      p.get("price", 0),
                "platform":   p.get("platform", ""),
                "scraped_at": p.get("scraped_at", now),
            }
            ops.append(UpdateOne(
                {"title_normalized": title_norm, "brand": brand},
                {
                    "$set": {
                        "title":              p.get("title"),
                        "current_price":      p.get("price"),
                        "original_price":     p.get("originalPrice"),
                        "discount_percent":   p.get("discount"),
                        "rating":             p.get("rating"),
                        "review_count":       p.get("reviews"),
                        "image_url":          p.get("image"),
                        "product_url":        p.get("product_link"),
                        "platform":           p.get("platform"),
                        "category":           p.get("category"),
                        "ai_score":           p.get("aiScore"),
                        "prices_by_platform": p.get("prices_by_platform", {}),
                        "updated_at":         now,
                    },
                    "$push":        {"price_history": price_entry},
                    "$setOnInsert": {"created_at": now},
                },
                upsert=True,
            ))

        if ops:
            result = await collection.bulk_write(ops, ordered=False)
            logger.info(
                f"[Orchestrator] MongoDB bulkWrite: {result.upserted_count} inserted, "
                f"{result.modified_count} updated ({len(ops)} total ops)"
            )
    except Exception as e:
        logger.warning(f"[Orchestrator] MongoDB persist error (non-fatal): {e}")


# ─────────────────────────────────────────────────────────────────────────────
# Main Entry
# ─────────────────────────────────────────────────────────────────────────────

# ── Retry threshold ───────────────────────────────────────────────────────────
# If fewer than this many products survive after the first query pass,
# trigger the automatic retry strategy with expanded / synonym queries.
MIN_PRODUCTS_RETRY = 5

# Maximum number of query variants to scrape per request.
# Keeps latency bounded when many variants are generated.
MAX_QUERY_VARIANTS = 3


async def _scrape_one_query(query_str: str, loop: asyncio.AbstractEventLoop) -> List[dict]:
    """
    Run all enabled scrapers for a single query string.
    Returns a flat list of frontend-normalised product dicts.
    """
    from app.services.scrapers.runner import run_scraper_in_process

    scraper_keys = ENABLED_PLATFORMS
    scraper_status: Dict[str, dict] = {}

    async def run_one(key: str):
        t0 = time.perf_counter()
        try:
            result = await asyncio.wait_for(
                loop.run_in_executor(_EXECUTOR, run_scraper_in_process, key, query_str),
                timeout=SCRAPER_TIMEOUT_SECS,
            )
            items   = result if isinstance(result, list) else []
            elapsed = round(time.perf_counter() - t0, 2)
            scraper_status[key] = {"status": "ok", "count": len(items), "secs": elapsed}
            logger.info(f"[{key.upper()}]['{query_str[:30]}'] ✓ {len(items)} products in {elapsed}s")
            return items
        except (asyncio.TimeoutError, FuturesTimeout):
            elapsed = round(time.perf_counter() - t0, 2)
            logger.warning(f"[{key.upper()}] ✗ Timed out after {elapsed}s")
            scraper_status[key] = {"status": "timeout", "count": 0, "secs": elapsed}
            return []
        except Exception as exc:
            elapsed = round(time.perf_counter() - t0, 2)
            logger.error(f"[{key.upper()}] ✗ Error after {elapsed}s: {exc}")
            scraper_status[key] = {"status": "error", "error": str(exc), "count": 0, "secs": elapsed}
            return []

    raw_results = await asyncio.gather(*[run_one(k) for k in scraper_keys])

    products = []
    for result in raw_results:
        for item in result:
            if not isinstance(item, dict):
                continue
            fe = to_frontend_dict(item)
            if not fe.get("title") or (fe.get("price", 0) or 0) <= 0:
                continue
            if len(fe.get("title", "")) < 4:
                continue
            products.append(fe)

    logger.info(
        f"[Orchestrator] query='{query_str[:40]}' → {len(products)} normalised products | "
        f"scrapers={list(scraper_status.items())}"
    )
    return products


async def run_all_scrapers(query: str) -> list:
    """
    Intelligent multi-query orchestrator:

    1.  Run the query through the QueryOptimizer to generate 1-5 variants.
    2.  Scrape each variant (up to MAX_QUERY_VARIANTS) in sequence — we
        avoid parallel variant scraping to keep latency predictable.
    3.  Merge & relevance-rank results from all variants.
    4.  Apply query-relevance filter + dedup.
    5.  If result count < MIN_PRODUCTS_RETRY, auto-retry with broader terms.
    6.  Persist to MongoDB. Return top 20.

    The scrapers themselves are still parallelised inside _scrape_one_query.
    This function adds the optimizer layer on top without touching scrapers.
    """
    loop       = asyncio.get_event_loop()
    wall_start = time.perf_counter()

    # ── Step 1: Optimise query ─────────────────────────────────────────────
    optimized = optimize_query(query)
    logger.info(
        f"[Orchestrator] QueryOptimizer: original='{query}' "
        f"category='{optimized.category}' confidence={optimized.confidence:.2f} "
        f"variants={optimized.queries[:3]}"
    )

    # ── Step 2: Scrape each variant (cap at MAX_QUERY_VARIANTS) ───────────
    variants_to_run = optimized.queries[:MAX_QUERY_VARIANTS]
    results_per_query: Dict[str, List[dict]] = {}

    for variant in variants_to_run:
        variant_products = await _scrape_one_query(variant, loop)
        results_per_query[variant] = variant_products
        # Early-exit: if we already have plenty of results, skip remaining variants
        total_so_far = sum(len(v) for v in results_per_query.values())
        if total_so_far >= MIN_PRODUCTS_EARLY_EXIT * 2:
            logger.info(
                f"[Orchestrator] Early-exit after {len(results_per_query)} variants "
                f"({total_so_far} products found)"
            )
            break

    # ── Step 3: Merge & relevance-rank across all variants ────────────────
    all_products = merge_and_rank(results_per_query, query, optimized, top_n=80)

    total_elapsed = round(time.perf_counter() - wall_start, 2)
    logger.info(
        f"[Orchestrator] {len(all_products)} merged products in {total_elapsed}s "
        f"from {len(results_per_query)} variant(s)"
    )

    # ── Step 4: Query-relevance filter (uses original query words) ─────────
    # We relax this filter when the optimizer detected a valid category
    # to avoid discarding synonym-matched products.
    if optimized.confidence >= 0.7:
        # Accept products that match ANY of the query variant words
        all_synonyms = " ".join(optimized.queries)
        relevant = [p for p in all_products if is_relevant(p, all_synonyms)]
    else:
        relevant = [p for p in all_products if is_relevant(p, query)]

    filtered_out = len(all_products) - len(relevant)
    if filtered_out > 0:
        logger.info(f"[Orchestrator] Relevance filter removed {filtered_out} products")

    # ── Step 5: Auto-retry if results are thin ────────────────────────────
    attempt = 1
    while len(relevant) < MIN_PRODUCTS_RETRY and attempt <= 3:
        logger.warning(
            f"[Orchestrator] Only {len(relevant)} products — "
            f"triggering retry attempt {attempt}"
        )
        retry_queries = build_retry_queries(query, attempt=attempt)
        for rq in retry_queries[:2]:              # max 2 retry variants per attempt
            if rq not in results_per_query:
                retry_products = await _scrape_one_query(rq, loop)
                results_per_query[rq] = retry_products
                relevant += [p for p in retry_products if is_relevant(p, rq)]
        attempt += 1

    # ── Step 6: Final dedup + sort ────────────────────────────────────────
    unique = deduplicate_products(relevant)

    # Primary sort: relevance score (set by merge_and_rank) → then price
    unique.sort(
        key=lambda x: (
            -(x.get("_relevance", 0) or 0),
            x.get("price", 999999) or 999999,
        )
    )

    # Strip internal _relevance key before returning to frontend
    for p in unique:
        p.pop("_relevance", None)

    final = unique[:20]

    # ── Persist to MongoDB ─────────────────────────────────────────────────
    asyncio.create_task(persist_to_mongo(final))

    logger.info(
        f"[Orchestrator] ✅ Returning {len(final)} products in "
        f"{round(time.perf_counter() - wall_start, 2)}s | "
        f"category='{optimized.category}' confidence={optimized.confidence:.2f}"
    )
    return final
