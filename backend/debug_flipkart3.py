"""
Debug Flipkart: Check multiple search URL variants for rating presence.
Tests both default layout and alternate layouts (sort by popularity, etc.)
"""
import asyncio, sys, os, re
os.environ["PYTHONUTF8"] = "1"
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except: pass

from playwright.async_api import async_playwright

RATING_SELECTORS = [
    "div.XQDdHH",       # current rating badge
    "div._3LWZlK",      # older rating badge
    "span.Y1HWO0",
    "div.hGSR34",
    "span._2_R_DZ",
    "div.gUuXy-",
    "span.Wphh3N",
    "div._2d4LTz",
    "div.AWMXU5",
    "div.iALgpC",
    "div._1lRcqv",
    "div.RcXBOT",
    "span.count",
    "[class*='rating']",
    "[class*='Rating']",
    "[class*='star']",
    "[class*='Star']",
    "[class*='review']",
    "[class*='Review']",
]

URLS = [
    ("Default", "https://www.flipkart.com/search?q=Nike+Shoes&otracker=search&marketplace=FLIPKART"),
    ("Sort Popular", "https://www.flipkart.com/search?q=Nike+Shoes&sort=popularity&otracker=search"),
    ("Sort Rating", "https://www.flipkart.com/search?q=Nike+Shoes&sort=recency&otracker=search"),
]

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.6422.112 Safari/537.36",
            viewport={"width": 1440, "height": 900}, locale="en-IN",
        )
        page = await ctx.new_page()

        for url_name, url in URLS:
            print(f"\n{'='*60}")
            print(f"TESTING: {url_name}")
            print(f"URL: {url}")
            await page.goto(url, timeout=35000, wait_until="domcontentloaded")
            try:
                close_btn = page.locator("button._2KpZ6l._2doB4z, button[class*='close']")
                await close_btn.first.click(timeout=3000)
            except: pass

            try:
                await page.wait_for_selector("div[data-id], a[data-id]", timeout=18000)
            except:
                print("  No cards found!")
                continue
            await asyncio.sleep(1)

            items = await page.query_selector_all("div[data-id], a[data-id]")
            print(f"  Found {len(items)} cards")

            # Check first 3 cards for rating selectors
            for idx in range(min(3, len(items))):
                item = items[idx]
                print(f"\n  --- Card {idx} ---")
                card_text = await item.inner_text()
                lines = [l.strip() for l in card_text.split("\n") if l.strip()]
                print(f"  Text: {lines[:6]}")

                found_rating_selectors = []
                for sel in RATING_SELECTORS:
                    try:
                        el = await item.query_selector(sel)
                        if el:
                            txt = (await el.inner_text()).strip()
                            found_rating_selectors.append(f"{sel} => '{txt}'")
                    except:
                        pass
                if found_rating_selectors:
                    print(f"  RATING SELECTORS FOUND: {found_rating_selectors}")
                else:
                    print(f"  NO RATING SELECTORS FOUND")

                # Check innerHTML for any rating-like classes
                html = await item.inner_html()
                rating_classes = re.findall(r'class="([^"]*(?:rat|star|review|score)[^"]*)"', html, re.IGNORECASE)
                if rating_classes:
                    print(f"  RATING-LIKE CLASSES: {rating_classes[:5]}")
                
                # Look for number patterns like "4.2" 
                num_patterns = re.findall(r'\b[1-5]\.[0-9]\b', card_text)
                if num_patterns:
                    print(f"  FLOAT PATTERNS (possible ratings): {num_patterns}")

            break  # Only test first URL for now, uncomment to test all

        await browser.close()
        print("\n\nDONE")

asyncio.run(test())
