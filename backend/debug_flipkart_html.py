"""
Debug Flipkart: Dump HTML of iPhone search cards to find rating/review elements.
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

        print(f"\nTESTING: iPhone (Electronics Layout) - HTML DUMP")
        await page.goto("https://www.flipkart.com/search?q=iPhone", timeout=35000, wait_until="domcontentloaded")
        
        try:
            await page.wait_for_selector("div[data-id], a[data-id]", timeout=18000)
        except:
            print("  No cards found!")
            await browser.close()
            return

        items = await page.query_selector_all("div[data-id], a[data-id]")
        
        for idx in range(min(1, len(items))):
            item = items[idx]
            html = await item.inner_html()
            print(f"--- HTML for Card {idx} ---")
            print(html)

        await browser.close()
        print("\nDONE")

asyncio.run(test())
