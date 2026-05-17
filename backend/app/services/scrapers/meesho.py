"""
Meesho.com Scraper — Production Grade
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Meesho is India's fastest-growing marketplace with aggressive pricing.
Extracts: title, price, original price, discount, rating, image, link.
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
    "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36",
]


def parse_price(text: str) -> float:
    cleaned = re.sub(r"[₹,Rs.\s]", "", text.strip())
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0


class MeeshoScraper:
    platform_name = "Meesho"

    async def scrape(self, query: str) -> list[dict]:
        products = []
        try:
            async with async_playwright() as p:
                launch_args = [
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-blink-features=AutomationControlled",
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
                    encoded_query = urllib.parse.quote_plus(query)
                    await page.goto(
                        f"https://www.meesho.com/search?q={encoded_query}",
                        timeout=25000,
                        wait_until="domcontentloaded",
                    )

                    # Meesho obfuscates all class names — wait for page to hydrate
                    # and product links (a[href*="/p/"]) to appear
                    try:
                        # Wait for ANY product-like content to appear
                        await page.wait_for_selector(
                            "a[href*='/p/'], div[data-testid], img[src*='meeshocdn'], img[src*='images.meesho']",
                            timeout=12000,
                        )
                    except Exception:
                        # Fallback: check page content for product indicators (no extra sleep)
                        try:
                            content = await page.content()
                            if "/p/" not in content:
                                logger.warning("[Meesho] Product grid not found.")
                                return []
                        except Exception:
                            logger.warning("[Meesho] Page load failed entirely.")
                            return []

                    await asyncio.sleep(random.uniform(0.3, 0.7))

                    # Scroll to trigger lazy loading (3 passes instead of 5)
                    for i in range(3):
                        await page.evaluate(f"window.scrollBy(0, {500 + i * 200})")
                        await asyncio.sleep(0.3)

                    # Meesho product cards are links with /p/ paths
                    items = await page.query_selector_all("a[href*='/p/']")
                    if len(items) < 2:
                        # Fallback: try broader selectors
                        items = await page.query_selector_all(
                            "div[class*='ProductList'] a, div[class*='Card'] a"
                        )
                    logger.info(f"[Meesho] Found {len(items)} raw items for '{query}'")

                    for item in items[:12]:
                        try:
                            # Get full text of the card
                            text = await item.inner_text()
                            lines = [l.strip() for l in text.split("\n") if l.strip()]
                            if len(lines) < 2:
                                continue

                            # === TITLE (usually first meaningful text line) ===
                            title = ""
                            for line in lines:
                                if len(line) > 5 and not line.startswith("₹") and "off" not in line.lower() and "free" not in line.lower():
                                    title = line
                                    break
                            if not title or len(title) < 4:
                                continue

                            # === LINK ===
                            tag_name = await item.evaluate("el => el.tagName")
                            raw_link = await item.get_attribute("href") if tag_name == "A" else ""
                            if not raw_link:
                                link_el = await item.query_selector("a[href]")
                                raw_link = await link_el.get_attribute("href") if link_el else ""
                            if not raw_link:
                                continue
                            full_link = (
                                raw_link if raw_link.startswith("http")
                                else f"https://www.meesho.com{raw_link}"
                            )

                            # === IMAGE ===
                            img_el = await item.query_selector("img[src*='meesho'], img[src*='images']")
                            if not img_el:
                                img_el = await item.query_selector("img[src]")
                            image = ""
                            if img_el:
                                image = (
                                    await img_el.get_attribute("src") or
                                    await img_el.get_attribute("data-src") or ""
                                )

                            # === PRICES from text ===
                            prices = re.findall(r"₹\s*([0-9,]+)", text)
                            price_val = 0.0
                            orig_price = 0.0
                            if prices:
                                price_val = parse_price(prices[0])
                                if len(prices) > 1:
                                    orig_price = parse_price(prices[1])

                            if price_val <= 0:
                                continue
                            if orig_price <= 0 or orig_price < price_val:
                                orig_price = price_val

                            # === DISCOUNT ===
                            discount = 0
                            disc_match = re.search(r"(\d+)%\s*off", text, re.IGNORECASE)
                            if disc_match:
                                discount = int(disc_match.group(1))
                            elif orig_price > price_val > 0:
                                discount = round((orig_price - price_val) / orig_price * 100)

                            # === RATING ===
                            rating = 0.0
                            rating_match = re.search(r"(\d+\.?\d*)\s*★", text)
                            if rating_match:
                                try:
                                    rating = float(rating_match.group(1))
                                except ValueError:
                                    pass

                            # === REVIEWS ===
                            reviews = 0
                            rev_match = re.search(r"(\d[\d,]*)\s*(?:review|rating)", text, re.IGNORECASE)
                            if rev_match:
                                try:
                                    reviews = int(rev_match.group(1).replace(",", ""))
                                except ValueError:
                                    pass

                            brand = title.split()[0] if title else "Meesho"

                            products.append({
                                "title":            title[:150],
                                "brand":            brand,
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
                            logger.debug(f"[Meesho] Item parse error: {item_err}")
                            continue

                except Exception as e:
                    logger.error(f"[Meesho] Scraper fault for '{query}': {e}")
                finally:
                    await context.close()
                    await browser.close()

        except Exception as outer_err:
            logger.error(f"[Meesho] Browser launch error: {outer_err}")

        logger.info(f"[Meesho] Returning {len(products)} products.")
        return products
