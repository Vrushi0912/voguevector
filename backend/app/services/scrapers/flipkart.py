"""
Flipkart.in Scraper — Production Grade
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Handles Flipkart's React-rendered pages with robust multi-layout selectors.
Extracts: title, price, MRP, discount, rating, reviews, image, buy link.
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
Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3]});
"""

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.112 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]


def parse_price(text: str) -> float:
    cleaned = re.sub(r"[₹,Rs.\s]", "", text.strip())
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0


class FlipkartScraper:
    platform_name = "Flipkart"

    async def scrape(self, query: str) -> list[dict]:
        products = []
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-setuid-sandbox",
                        "--disable-dev-shm-usage",
                        "--disable-blink-features=AutomationControlled",
                        "--disable-extensions",
                        "--disable-gpu",
                        "--no-zygote",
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
                        f"https://www.flipkart.com/search?q={encoded_query}&otracker=search&marketplace=FLIPKART",
                        timeout=28000,
                        wait_until="commit",
                    )

                    # Dismiss login popup if present
                    try:
                        close_btn = page.locator("button._2KpZ6l._2doB4z, button[class*='close'], span[role='button']:has-text('✕')")
                        await close_btn.first.click(timeout=3000)
                    except Exception:
                        pass

                    # Wait for product cards
                    try:
                        await page.wait_for_selector(
                            "div[data-id], a[data-id], div._75nlfW, div.tUxRFH", timeout=12000
                        )
                    except Exception:
                        logger.warning("[Flipkart] Product cards not found.")
                        return []

                    await asyncio.sleep(random.uniform(0.3, 0.7))

                    items = await page.query_selector_all("div[data-id], a[data-id]")
                    if len(items) < 3:
                        items = await page.query_selector_all("div._75nlfW, div.tUxRFH")
                    logger.info(f"[Flipkart] Found {len(items)} raw items for '{query}'")

                    for item in items[:12]:
                        try:
                            # === BRAND (Flipkart shows brand in a separate div) ===
                            brand_el = await item.query_selector("div.Fo1I0b, div.syl9yP, div._2WkVRV")
                            brand = (await brand_el.inner_text()).strip() if brand_el else ""

                            # === TITLE ===
                            title_el = (
                                await item.query_selector("div.RG5Slk") or
                                await item.query_selector("a.atJtCj") or
                                await item.query_selector("a[title]") or
                                await item.query_selector("div._4rR01T") or
                                await item.query_selector("a.s1Q9rs") or
                                await item.query_selector("a.IRpwTa") or
                                await item.query_selector("div.KzDlHZ") or
                                await item.query_selector("a.WKTcLC") or
                                await item.query_selector("div._2B099V")
                            )
                            if not title_el:
                                continue
                            title = await title_el.get_attribute("title") or (await title_el.inner_text()).strip()
                            if not title or len(title) < 4:
                                continue

                            # Prepend brand if title doesn't already start with it
                            if brand and not title.lower().startswith(brand.lower()):
                                title = f"{brand} {title}"

                            # === LINK ===
                            link_el = await item.query_selector("a[href*='/p/'], a[href*='flipkart.com']")
                            if not link_el:
                                link_el = await item.query_selector("a[href]")
                            raw_link = await link_el.get_attribute("href") if link_el else ""
                            if not raw_link:
                                continue
                            full_link = (
                                raw_link if raw_link.startswith("http")
                                else f"https://www.flipkart.com{raw_link}"
                            )

                            # === IMAGE ===
                            img_el = await item.query_selector("img[src*='rukminim']")
                            if not img_el:
                                img_el = await item.query_selector("img.MZeksS, img.DByuf4, img._396cs4")
                            if not img_el:
                                img_el = await item.query_selector("img[src]")
                            image = await img_el.get_attribute("src") if img_el else ""
                            if image and "/128/" in image:
                                image = image.replace("/128/", "/416/")
                            elif image and "/200/" in image:
                                image = image.replace("/200/", "/416/")

                            # === PRICES via regex on full text ===
                            price_val = 0.0
                            orig_price = 0.0

                            # Try dedicated price selectors first
                            price_el = (
                                await item.query_selector("div.hZ3P6w") or
                                await item.query_selector("div.Nx9bqj") or
                                await item.query_selector("div._30jeq3")
                            )
                            if price_el:
                                price_val = parse_price(await price_el.inner_text())

                            orig_el = (
                                await item.query_selector("div.kRYCnD") or
                                await item.query_selector("div.yRaY8j") or
                                await item.query_selector("div._3I9_wc")
                            )
                            if orig_el:
                                orig_price = parse_price(await orig_el.inner_text())

                            # Fallback: regex from inner_text
                            if price_val <= 0:
                                text_content = await item.inner_text()
                                prices = re.findall(r"₹\s*([0-9,]+)", text_content)
                                if prices:
                                    price_val = parse_price(prices[0])
                                    if len(prices) > 1 and orig_price <= 0:
                                        orig_price = parse_price(prices[1])

                            if price_val <= 0:
                                continue
                            if orig_price <= 0 or orig_price > price_val * 5:
                                orig_price = price_val
                            if orig_price < price_val:
                                orig_price = price_val

                            # === DISCOUNT ===
                            disc_el = (
                                await item.query_selector("div.HQe8jr span") or
                                await item.query_selector("div.UkUFwK") or
                                await item.query_selector("div._3Ay6Sb") or
                                await item.query_selector("span._3Ay6Sb")
                            )
                            discount = 0
                            if disc_el:
                                disc_text = (await disc_el.inner_text()).replace("%", "").replace("off", "").replace("OFF", "").strip()
                                try:
                                    discount = int(re.sub(r"[^\d]", "", disc_text))
                                except ValueError:
                                    pass
                            if discount == 0 and orig_price > price_val > 0:
                                discount = round((orig_price - price_val) / orig_price * 100)
                            if discount > 95:
                                discount = 0
                                orig_price = price_val

                            # === RATING & REVIEWS ===
                            rating = None
                            reviews = 0
                            
                            # 1. Try dedicated rating badge selectors (including older/alternate classes)
                            rating_el = await item.query_selector("div.XQDdHH, div.MKiFS6, div._3LWZlK, div.hGSR34, span.Y1HWO0, div.gUuXy-, [class*='rating-badge'], [class*='RatingBadge']")
                            if rating_el:
                                try:
                                    r_text = (await rating_el.inner_text()).strip()
                                    r_match = re.search(r"([1-5]\.\d)", r_text)
                                    if r_match:
                                        rating = float(r_match.group(1))
                                    
                                    # Fallback: check 'title' attribute (e.g. "4.2 Stars")
                                    if rating is None:
                                        r_title = await rating_el.get_attribute("title")
                                        if r_title:
                                            t_match = re.search(r"([1-5]\.\d)", r_title)
                                            if t_match:
                                                rating = float(t_match.group(1))
                                except (ValueError, TypeError):
                                    pass

                            # 2. Try dedicated review count selectors
                            reviews_el = await item.query_selector("span.Wphh3N, span.PvbNMB, span._2_R_DZ, span.ky-UrP, [class*='rating-count'], [class*='review-count']")
                            if reviews_el:
                                try:
                                    rev_text = (await reviews_el.inner_text()).strip()
                                    # Handle "(1,234)" or "1,234 Ratings"
                                    rev_match = re.search(r"([\d,]+)", rev_text)
                                    if rev_match:
                                        reviews = int(rev_match.group(1).replace(",", ""))
                                except (ValueError, TypeError):
                                    pass

                            # 3. Text-based fallbacks (Aggressive)
                            if rating is None or reviews == 0:
                                card_text = await item.inner_text()
                                
                                # Rating fallback
                                if rating is None:
                                    # Match "4.2" or "4.2 ★" or "4.5★"
                                    rating_match = re.search(r"([1-5]\.\d)\s*[★✦⭐]", card_text)
                                    if rating_match:
                                        rating = float(rating_match.group(1))
                                    else:
                                        # Match mashed up "4.61,92,595 Ratings" or "4.6(1,234)"
                                        combined_match = re.search(r"([1-5]\.\d)\s*\(?([\d,]+)\)?\s*[Rr]atings?", card_text)
                                        if combined_match:
                                            rating = float(combined_match.group(1))
                                            if reviews == 0:
                                                reviews = int(combined_match.group(2).replace(",", ""))
                                        else:
                                            # Match standalone "X.X" that looks like a rating (1.0-5.0)
                                            standalone_match = re.search(r"\b([1-5]\.\d)\b", card_text)
                                            if standalone_match:
                                                rating = float(standalone_match.group(1))

                                # Reviews fallback
                                if reviews == 0:
                                    # Search for "1,234 Ratings" or "1,234 Reviews" or "(1,234)"
                                    rev_match = re.search(r"\(?([\d,]+)\)?\s*(?:Ratings?|Reviews?)", card_text, re.IGNORECASE)
                                    if not rev_match:
                                        # Just look for bracketed numbers like (1,234) which are almost always review counts
                                        rev_match = re.search(r"\((\d[\d,]*)\)", card_text)
                                    
                                    if rev_match:
                                        reviews = int(rev_match.group(1).replace(",", ""))



                            # Final validation
                            if rating is not None and (rating < 0 or rating > 5.0):
                                rating = None


                            if not brand:
                                brand = title.split()[0] if title else "Unknown"

                            products.append({
                                "title":            title[:150],
                                "brand":            brand,
                                "current_price":    round(price_val, 2),
                                "original_price":   round(orig_price, 2),
                                "discount_percent": discount,
                                "rating":           round(rating, 1) if rating is not None else None,
                                "review_count":     reviews,
                                "image_url":        image,
                                "product_url":      full_link,
                                "platform":         self.platform_name,
                                "category":         query.strip(),
                                "scraped_at":       datetime.now(timezone.utc).isoformat(),
                            })

                        except Exception as item_err:
                            logger.debug(f"[Flipkart] Item parse error: {item_err}")
                            continue

                except Exception as e:
                    logger.error(f"[Flipkart] Scraper fault for '{query}': {e}")
                finally:
                    await context.close()
                    await browser.close()

        except Exception as outer_err:
            logger.error(f"[Flipkart] Browser launch error: {outer_err}")

        logger.info(f"[Flipkart] Returning {len(products)} products.")
        return products
