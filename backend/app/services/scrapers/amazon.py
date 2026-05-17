"""
Amazon.in Scraper — Production Grade
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Extracts: title, brand, price, MRP, discount, rating, review_count, image, buy link.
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
Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
Object.defineProperty(navigator, 'languages', {get: () => ['en-IN', 'en', 'hi']});
"""

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.112 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.6367.201 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.60 Safari/537.36",
]

# Known Indian fashion/shoe brands for better brand extraction
KNOWN_BRANDS = {
    "nike", "adidas", "puma", "reebok", "skechers", "bata", "red", "campus",
    "sparx", "action", "liberty", "woodland", "hm", "zara", "levi", "levis",
    "allen", "peter", "van", "arrow", "raymond", "mufti", "fastrack", "titan",
    "fossil", "samsung", "apple", "boat", "noise", "flipkart", "amazon",
    "wildcraft", "decathlon", "vector", "underarmour", "new", "asics", "fila",
    "crocs", "vans", "converse", "tommy", "calvin", "ralph", "gucci", "louis",
    "myntra", "ajio", "meesho", "snapdeal",
}


def parse_price(text: str) -> float:
    """Strip ₹, commas, Rs., and parse float."""
    cleaned = re.sub(r"[₹,Rs.\s]", "", text.strip())
    try:
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0


def extract_brand(title: str) -> str:
    """Extract brand from title — first word if known brand, else first word."""
    words = title.split()
    if not words:
        return "Unknown"
    first = words[0].lower().rstrip("'s")
    if first in KNOWN_BRANDS:
        return words[0]
    # Check first two words for multi-word brands
    if len(words) > 1:
        two = f"{words[0]} {words[1]}".lower()
        for brand in KNOWN_BRANDS:
            if two.startswith(brand):
                return f"{words[0]} {words[1]}"
    return words[0]


class AmazonScraper:
    platform_name = "Amazon"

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
                        "--disable-features=IsolateOrigins,site-per-process",
                        "--window-size=1920,1080",
                        "--disable-extensions",
                        "--disable-gpu",
                        "--no-zygote",
                        "--renderer-process-limit=1",
                    ],
                )
                context = await browser.new_context(
                    user_agent=random.choice(USER_AGENTS),
                    viewport={"width": 1920, "height": 1080},
                    locale="en-IN",
                    timezone_id="Asia/Kolkata",
                    extra_http_headers={
                        "Accept-Language": "en-IN,en;q=0.9",
                        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
                    },
                )
                page = await context.new_page()
                await page.add_init_script(STEALTH_SCRIPT)

                try:
                    encoded_query = urllib.parse.quote_plus(query)
                    await page.goto(
                        f"https://www.amazon.in/s?k={encoded_query}&ref=nb_sb_noss",
                        timeout=30000,
                        wait_until="commit",
                    )

                    try:
                        await page.wait_for_selector(
                            "[data-component-type='s-search-result']", timeout=12000
                        )
                    except Exception:
                        logger.warning("[Amazon] Search results selector timed out — possible captcha or empty results.")
                        return []

                    await asyncio.sleep(random.uniform(0.3, 0.8))

                    items = await page.query_selector_all(
                        "[data-component-type='s-search-result']"
                    )
                    logger.info(f"[Amazon] Found {len(items)} raw items for '{query}'")

                    for item in items[:12]:
                        try:
                            # === TITLE ===
                            # Amazon.in 2025 layout: h2 = brand only
                            # Real title is in the first a[href*='/dp/'] link text
                            title = ""

                            # 1. Try first product link text (most reliable)
                            dp_links = await item.query_selector_all("a[href*='/dp/']")
                            for dp_link in dp_links[:3]:
                                link_text = (await dp_link.inner_text()).strip()
                                if len(link_text) > len(title) and len(link_text) > 8:
                                    title = link_text
                                    break

                            # 2. Fallback: scan card inner_text for the longest meaningful line
                            if len(title) < 8:
                                full_text = await item.inner_text()
                                lines = [l.strip() for l in full_text.split("\n") if l.strip()]
                                for line in lines:
                                    # Skip noise: prices, ratings, badges, short labels
                                    if line.startswith("₹") or line.startswith("M.R.P"):
                                        continue
                                    if line in ("Amazon's Choice", "Best seller", "Great Summer Deal", "Price, product page"):
                                        continue
                                    if len(line) > 15 and len(line) > len(title):
                                        title = line
                                        break

                            if not title or len(title) < 5:
                                continue

                            # === LINK ===
                            link_el = (
                                await item.query_selector("h2 a.a-link-normal") or
                                await item.query_selector("a.a-link-normal[href*='/dp/']") or
                                await item.query_selector("a.a-link-normal")
                            )
                            raw_link = await link_el.get_attribute("href") if link_el else ""
                            if not raw_link:
                                continue
                            full_link = (
                                raw_link if raw_link.startswith("http")
                                else f"https://www.amazon.in{raw_link}"
                            )
                            # Clean to canonical /dp/ URL
                            dp_match = re.search(r"(/dp/[A-Z0-9]+)", full_link)
                            if dp_match:
                                full_link = f"https://www.amazon.in{dp_match.group(1)}"

                            # === IMAGE ===
                            img_el = await item.query_selector(".s-image")
                            image = await img_el.get_attribute("src") if img_el else ""
                            if image and "._AC_" in image:
                                image = re.sub(r"\._AC_.*?\.", "._AC_SL500_.", image)

                            # === CURRENT PRICE ===
                            price_el = await item.query_selector(".a-price-whole")
                            if not price_el:
                                continue
                            price_text = (await price_el.inner_text()).replace(",", "").replace(".", "").strip()
                            try:
                                price_val = float(price_text)
                            except ValueError:
                                continue
                            if price_val <= 0:
                                continue

                            # === ORIGINAL PRICE (MRP) ===
                            orig_el = await item.query_selector(".a-price.a-text-price span.a-offscreen")
                            orig_price = price_val
                            if orig_el:
                                orig_price = parse_price(await orig_el.inner_text()) or price_val

                            # Sanity: orig must be >= price
                            if orig_price < price_val:
                                orig_price = price_val

                            # === RATING ===
                            rating = 0.0
                            rating_el = await item.query_selector("span[aria-label*='out of 5']")
                            if rating_el:
                                rating_label = await rating_el.get_attribute("aria-label") or ""
                                try:
                                    rating = float(rating_label.split(" out")[0].strip())
                                except ValueError:
                                    pass
                            # Text fallback: look for "X.X out of 5 stars" in inner text
                            # Reuse cached text_content to avoid extra DOM call
                            if rating == 0:
                                if 'text_content' not in dir():
                                    text_content = await item.inner_text()
                                rating_match = re.search(r"(\d\.\d)\s*(?:out of 5|stars)", text_content)
                                if rating_match:
                                    try:
                                        rating = float(rating_match.group(1))
                                    except ValueError:
                                        pass

                            # === REVIEW COUNT ===
                            reviews = 0
                            reviews_el = await item.query_selector(
                                "span[aria-label$='ratings'], span[aria-label$='rating']"
                            )
                            if reviews_el:
                                rev_label = await reviews_el.get_attribute("aria-label") or ""
                                try:
                                    # Handle "2,289 ratings" or "105 ratings"
                                    rev_num = rev_label.split(" ")[0].replace(",", "")
                                    reviews = int(rev_num)
                                except (ValueError, IndexError):
                                    pass
                            # Text fallback: look for "(X.XK)" or "(XXX)" patterns
                            if reviews == 0:
                                text_content = text_content if 'text_content' in dir() else await item.inner_text()
                                rev_match = re.search(r"\((\d[\d,.]*[KkMm]?)\)", text_content)
                                if rev_match:
                                    rev_str = rev_match.group(1).replace(",", "")
                                    if rev_str.upper().endswith("K"):
                                        reviews = int(float(rev_str[:-1]) * 1000)
                                    elif rev_str.upper().endswith("M"):
                                        reviews = int(float(rev_str[:-1]) * 1000000)
                                    else:
                                        try:
                                            reviews = int(float(rev_str))
                                        except ValueError:
                                            pass

                            # === DISCOUNT ===
                            discount = 0
                            if orig_price > price_val > 0:
                                discount = round((orig_price - price_val) / orig_price * 100)

                            # === BRAND ===
                            brand = extract_brand(title)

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
                            logger.debug(f"[Amazon] Item parse error: {item_err}")
                            continue

                except Exception as e:
                    logger.error(f"[Amazon] Scraper fault for '{query}': {e}")
                finally:
                    await context.close()
                    await browser.close()

        except Exception as outer_err:
            logger.error(f"[Amazon] Browser launch error: {outer_err}")

        logger.info(f"[Amazon] Returning {len(products)} products.")
        return products
