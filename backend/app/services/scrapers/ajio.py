"""
Ajio.com Scraper — Production Grade
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Ajio is a Reliance-backed fashion platform with designer brands.
Extracts: brand, title, price, MRP, discount, rating, image, buy link.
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
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.112 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.1 Safari/605.1.15",
]


def parse_price(text: str) -> float:
    cleaned = re.sub(r"[₹,Rs.\s]", "", text.strip())
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0


class AjioScraper:
    platform_name = "Ajio"

    async def scrape(self, query: str) -> list[dict]:
        products = []
        try:
            async with async_playwright() as p:
                try:
                    browser = await p.firefox.launch(
                        headless=True,
                        args=[
                            "--no-sandbox",
                            "--disable-setuid-sandbox",
                            "--disable-dev-shm-usage",
                        ],
                    )
                except Exception:
                    # Fallback to chromium if firefox not installed
                    browser = await p.chromium.launch(
                        channel="msedge",
                        headless=True,
                        args=[
                            "--no-sandbox",
                            "--disable-setuid-sandbox",
                            "--disable-dev-shm-usage",
                            "--disable-blink-features=AutomationControlled",
                        ],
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
                    encoded_query = urllib.parse.quote_plus(query)
                    await page.goto(
                        f"https://www.ajio.com/search/?text={encoded_query}",
                        timeout=25000,
                        wait_until="domcontentloaded",
                    )

                    # Ajio is heavily React-based with lazy loading
                    try:
                        await page.wait_for_selector(
                            ".item.rilrtl-products-list__item, .rilrtl-products-list__item, img[src*='ajiostatic'], img[src*='assets.ajio']",
                            timeout=15000,
                        )
                    except Exception:
                        # Fallback: check page content for product indicators
                        try:
                            content = await page.content()
                            if "rilrtl-products-list" not in content and "ajiostatic" not in content:
                                logger.warning("[Ajio] Product grid not found.")
                                return []
                        except Exception:
                            logger.warning("[Ajio] Page load failed.")
                            return []

                    await asyncio.sleep(random.uniform(0.5, 1.0))

                    # Scroll to load lazy-loaded images (3 passes instead of 5)
                    for i in range(3):
                        await page.evaluate(f"window.scrollBy(0, {500 + i * 200})")
                        await asyncio.sleep(0.3)

                    items = await page.query_selector_all(
                        ".item.rilrtl-products-list__item, li.rilrtl-products-list__item"
                    )
                    if len(items) < 2:
                        items = await page.query_selector_all(".rilrtl-products-list__item")
                    if len(items) < 2:
                        # Broadest fallback
                        items = await page.query_selector_all("div[class*='item'] a[href*='/p/']")
                    logger.info(f"[Ajio] Found {len(items)} raw items for '{query}'")

                    for item in items[:12]:
                        try:
                            # === BRAND ===
                            brand_el = await item.query_selector(".brand, .nameTxt, strong")
                            brand = (await brand_el.inner_text()).strip() if brand_el else ""

                            # === PRODUCT NAME / TITLE ===
                            name_el = (
                                await item.query_selector(".nameTxt") or
                                await item.query_selector(".desc") or
                                await item.query_selector("p.nameTxt")
                            )
                            product_name = (await name_el.inner_text()).strip() if name_el else ""
                            title = f"{brand} {product_name}".strip()
                            if not title or len(title) < 4:
                                continue

                            # === LINK ===
                            link_el = await item.query_selector("a[href]")
                            raw_link = await link_el.get_attribute("href") if link_el else ""
                            if not raw_link:
                                continue
                            full_link = (
                                raw_link if raw_link.startswith("http")
                                else f"https://www.ajio.com{raw_link}"
                            )

                            # === IMAGE ===
                            img_el = (
                                await item.query_selector("img[src*='ajiostatic']") or
                                await item.query_selector("img[src*='assets.ajio']") or
                                await item.query_selector("img[data-src]") or
                                await item.query_selector("img")
                            )
                            image = ""
                            if img_el:
                                image = (
                                    await img_el.get_attribute("src") or
                                    await img_el.get_attribute("data-src") or ""
                                )

                            # === PRICES - try selectors first, then regex fallback ===
                            price_el = (
                                await item.query_selector(".price strong") or
                                await item.query_selector(".prod-sp") or
                                await item.query_selector("span[class*='price']")
                            )
                            price_val = 0.0
                            if price_el:
                                price_val = parse_price(await price_el.inner_text())

                            orig_el = (
                                await item.query_selector(".prod-cp") or
                                await item.query_selector("span.orginal-price")
                            )
                            orig_price = price_val
                            if orig_el:
                                parsed = parse_price(await orig_el.inner_text())
                                if parsed > price_val:
                                    orig_price = parsed

                            # Regex fallback
                            if price_val <= 0:
                                text_content = await item.inner_text()
                                prices = re.findall(r"₹\s*([0-9,]+)", text_content)
                                if prices:
                                    price_val = parse_price(prices[0])
                                    if len(prices) > 1:
                                        p2 = parse_price(prices[1])
                                        if p2 > price_val:
                                            orig_price = p2

                            if price_val <= 0:
                                continue
                            if orig_price < price_val:
                                orig_price = price_val

                            # === DISCOUNT ===
                            disc_el = await item.query_selector(".discount, .prod-discount")
                            discount = 0
                            if disc_el:
                                disc_text = (await disc_el.inner_text()).replace("(", "").replace(")", "").replace("%", "").replace("off", "").replace("OFF", "").strip()
                                try:
                                    discount = int(re.sub(r"[^\d]", "", disc_text))
                                except ValueError:
                                    pass
                            if discount == 0 and orig_price > price_val > 0:
                                discount = round((orig_price - price_val) / orig_price * 100)

                            # === RATING ===
                            rating_el = await item.query_selector(".rating-container span, .prod-rating")
                            rating = 0.0
                            if rating_el:
                                try:
                                    rating = float((await rating_el.inner_text()).strip().split()[0])
                                except (ValueError, IndexError):
                                    pass

                            # === REVIEW COUNT ===
                            reviews = 0
                            reviews_el = await item.query_selector(".rating-count, .prod-reviews")
                            if reviews_el:
                                rc_text = (await reviews_el.inner_text()).replace(",", "").strip()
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
                            logger.debug(f"[Ajio] Item parse error: {item_err}")
                            continue

                except Exception as e:
                    logger.error(f"[Ajio] Scraper fault for '{query}': {e}")
                finally:
                    await context.close()
                    await browser.close()

        except Exception as outer_err:
            logger.error(f"[Ajio] Browser launch error: {outer_err}")

        logger.info(f"[Ajio] Returning {len(products)} products.")
        return products
