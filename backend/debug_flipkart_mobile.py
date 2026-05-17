"""
Debug Flipkart: Test mobile user agent to see if ratings appear in fashion grid.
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
        # Use a mobile user agent
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
            viewport={"width": 375, "height": 812},
            is_mobile=True,
            has_touch=True,
            locale="en-IN",
        )
        page = await ctx.new_page()

        print(f"\nTESTING: Watch (MOBILE VIEW)")
        await page.goto("https://www.flipkart.com/search?q=Watch", timeout=35000, wait_until="domcontentloaded")
        
        try:
            await page.wait_for_selector("div[data-id], a[data-id]", timeout=18000)
        except:
            print("  No cards found!")
            # Try different mobile selectors
            items = await page.query_selector_all("div._1AtVbE, div._2kHMtA, div._1xHGtK")
            if not items:
                await browser.close()
                return
        else:
            items = await page.query_selector_all("div[data-id], a[data-id]")

        print(f"  Found {len(items)} cards")

        for idx in range(min(3, len(items))):
            item = items[idx]
            print(f"\n  --- Card {idx} ---")
            card_text = await item.inner_text()
            print(f"  Text: {card_text[:200].replace('\n', ' | ')}")
            
            # Check for rating badge in mobile view
            # Mobile often uses different classes
            rating_badge = await item.query_selector("div._3LWZlK, span._2_R_DZ, div.XQDdHH, div._30H77F")
            if rating_badge:
                print(f"    Rating Found: {await rating_badge.inner_text()}")

        await browser.close()
        print("\nDONE")

asyncio.run(test())
