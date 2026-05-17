"""
Debug Flipkart: Search for 'Watch' and dump HTML/Text to find missing ratings.
"""
import asyncio, sys, os, re
os.environ["PYTHONUTF8"] = "1"
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except: pass

from playwright.async_api import async_playwright

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.6422.112 Safari/537.36",
            viewport={"width": 1440, "height": 900}, locale="en-IN",
        )
        page = await ctx.new_page()

        print(f"\nTESTING: Watch (Fashion/Watch Layout)")
        await page.goto("https://www.flipkart.com/search?q=Watch", timeout=35000, wait_until="domcontentloaded")
        
        try:
            await page.wait_for_selector("div[data-id], a[data-id]", timeout=18000)
        except:
            print("  No cards found!")
            await browser.close()
            return

        items = await page.query_selector_all("div[data-id], a[data-id]")
        print(f"  Found {len(items)} cards")

        for idx in range(min(5, len(items))):
            item = items[idx]
            print(f"\n  --- Card {idx} ---")
            card_text = await item.inner_text()
            print(f"  Text: {card_text[:200].replace('\n', ' | ')}")
            
            # Check for ANY rating/review like elements
            rating_elements = await item.query_selector_all("[class*='rat'], [class*='star'], [class*='review'], [class*='MKi'], [class*='XQD']")
            for el in rating_elements:
                cls = await el.get_attribute("class")
                txt = (await el.inner_text()).strip()
                print(f"    Potential Match: class='{cls}' text='{txt}'")
            
            # Also check if it's a grid layout vs list layout
            # Grid layout (common for fashion) often puts ratings in a different place or omits them.
            
        await browser.close()
        print("\nDONE")

asyncio.run(test())
