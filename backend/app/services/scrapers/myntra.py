"""
Myntra.com Scraper — Production Grade
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Myntra is a React SPA that hydrates client-side. We wait for the product grid.
Extracts: brand, product name, price, MRP, discount %, rating, image, link.
Returns plain dicts. NO mock data. NO fallback fake data.
"""
import asyncio
import random
import re
import urllib.parse
from datetime import datetime, timezone
from playwright.async_api import async_playwright
from loguru import logger

STEALTH_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
window.chrome = { runtime: {} };
Object.defineProperty(navigator, 'languages', {get: () => ['en-IN', 'en']});
"""

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.112 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]


def parse_price(text: str) -> float:
    cleaned = re.sub(r"[₹,Rs.\s]", "", text.strip())
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0


class MyntraScraper:
    platform_name = "Myntra"

    async def scrape(self, query: str) -> list[dict]:
        products = []
        try:
            async with async_playwright() as p:
                launch_args = [
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-blink-features=AutomationControlled",
                    "--disable-http2",
                ]
                try:
                    browser = await p.chromium.launch(
                        channel="msedge",
                        headless=True,
                        args=launch_args,
                    )
                except Exception:
                    browser = await p.chromium.launch(
                        headless=True,
                        args=launch_args,
                    )
                context = await browser.new_context(
                    user_agent=random.choice(USER_AGENTS),
                    viewport={"width": 1440, "height": 900},
                    locale="en-IN",
                    extra_http_headers={"Accept-Language": "en-IN,en;q=0.9"},
                )
                page = await context.new_page()
                await page.add_init_script(STEALTH_SCRIPT)

                try:
                    # Myntra URL uses dashes for category slugs
                    slug_query = re.sub(r"\s+", "-", query.strip().lower())
                    encoded_query = urllib.parse.quote_plus(query)

                    # Try search URL first (more reliable), slug as fallback
                    loaded = False
                    urls = [
                        f"https://www.myntra.com/{slug_query}?rawQuery={encoded_query}",
                        f"https://www.myntra.com/search?q={encoded_query}",
                    ]
                    for url in urls:
                        try:
                            await page.goto(url, timeout=18000, wait_until="domcontentloaded")
                            await page.wait_for_selector(
                                ".product-base, li.product-base, .results-base",
                                timeout=10000,
                            )
                            loaded = True
                            logger.info(f"[Myntra] Loaded: {url}")
                            break
                        except Exception as url_err:
                            logger.debug(f"[Myntra] URL failed: {url} -> {url_err}")
                            continue

                    if not loaded:
                        logger.warning("[Myntra] Could not load product grid.")
                        return []

                    await asyncio.sleep(random.uniform(0.3, 0.8))

                    items = await page.query_selector_all("li.product-base, .product-base")
                    logger.info(f"[Myntra] Found {len(items)} raw items for '{query}'")

                    for item in items[:12]:
                        try:
                            # === BRAND ===
                            brand_el = await item.query_selector(".product-brand")
                            brand = (await brand_el.inner_text()).strip() if brand_el else ""

                            # === PRODUCT NAME ===
                            name_el = await item.query_selector(".product-product")
                            product_name = (await name_el.inner_text()).strip() if name_el else ""

                            title = f"{brand} {product_name}".strip()
                            if not title or len(title) < 4:
                                continue

                            # === LINK ===
                            link_el = await item.query_selector("a[href]")
                            raw_link = await link_el.get_attribute("href") if link_el else ""
                            if not raw_link:
                                continue
                            if raw_link.startswith("http"):
                                full_link = raw_link
                            elif raw_link.startswith("/"):
                                full_link = f"https://www.myntra.com{raw_link}"
                            else:
                                full_link = f"https://www.myntra.com/{raw_link}"

                            # === IMAGE ===
                            img_el = await item.query_selector("img[src], img[data-src]")
                            image = ""
                            if img_el:
                                image = (
                                    await img_el.get_attribute("src") or
                                    await img_el.get_attribute("data-src") or ""
                                )
                            if image and "/h_" in image:
                                image = re.sub(r"/h_\d+", "/h_720", image)
                                image = re.sub(r"/w_\d+", "/w_540", image)

                            # === CURRENT PRICE ===
                            price_el = (
                                await item.query_selector(".product-discountedPrice") or
                                await item.query_selector(".product-price span")
                            )
                            if not price_el:
                                continue
                            price_text = await price_el.inner_text()
                            price_val = parse_price(price_text)
                            if price_val <= 0:
                                continue

                            # === ORIGINAL PRICE ===
                            orig_el = await item.query_selector(".product-strike")
                            orig_price = price_val
                            if orig_el:
                                parsed = parse_price(await orig_el.inner_text())
                                if parsed > price_val:
                                    orig_price = parsed

                            # === DISCOUNT ===
                            disc_el = await item.query_selector(".product-discountPercentage")
                            discount = 0
                            if disc_el:
                                disc_text = (await disc_el.inner_text()).replace("(", "").replace("%", "").replace("OFF", "").replace("off", "").strip()
                                try:
                                    discount = int(re.sub(r"[^\d]", "", disc_text))
                                except ValueError:
                                    pass
                            if discount == 0 and orig_price > price_val > 0:
                                discount = round((orig_price - price_val) / orig_price * 100)

                            # === RATING ===
                            rating_el = await item.query_selector(".product-ratingsContainer span")
                            rating = 0.0
                            if rating_el:
                                try:
                                    rating = float((await rating_el.inner_text()).strip())
                                except ValueError:
                                    pass

                            # === REVIEW COUNT ===
                            reviews = 0
                            ratings_count_el = await item.query_selector(".product-ratingsCount")
                            if ratings_count_el:
                                rc_text = (await ratings_count_el.inner_text()).replace(",", "").strip()
                                digits = re.sub(r"[^\d]", "", rc_text)
                                if digits:
                                    reviews = int(digits)

                            products.append({
                                "title":            title[:150],
                                "brand":            brand or title.split()[0],
                                "current_price":    round(price_val, 2),
                                "original_price":   round(orig_price, 2),
                                "discount_percent": discount,
                                "rating":           round(rating, 1),
                                "review_count":     reviews,
                                "image_url":        image,
                                "product_url":      full_link,
                                "platform":         self.platform_name,
                                "category":         query.strip(),
                                "scraped_at":       datetime.now(timezone.utc).isoformat(),
                            })

                        except Exception as item_err:
                            logger.debug(f"[Myntra] Item parse error: {item_err}")
                            continue

                except Exception as e:
                    logger.error(f"[Myntra] Scraper fault for '{query}': {e}")
                finally:
                    await context.close()
                    await browser.close()

        except Exception as outer_err:
            logger.error(f"[Myntra] Browser launch error: {outer_err}")

        logger.info(f"[Myntra] Returning {len(products)} products.")
        return products
