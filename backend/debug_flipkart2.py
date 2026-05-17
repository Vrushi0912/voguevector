"""Debug Flipkart - dump full card text"""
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
            viewport={"width": 1920, "height": 1080}, locale="en-IN",
        )
        page = await ctx.new_page()
        await page.goto("https://www.flipkart.com/search?q=Nike+Shoes", timeout=35000, wait_until="domcontentloaded")
        try:
            close_btn = page.locator("button._2KpZ6l._2doB4z, button[class*='close']")
            await close_btn.first.click(timeout=3000)
        except: pass
        
        await page.wait_for_selector("div[data-id], a[data-id]", timeout=18000)
        await asyncio.sleep(1)

        items = await page.query_selector_all("div[data-id], a[data-id]")
        
        # Dump first 5 items full text
        for idx in range(min(5, len(items))):
            item = items[idx]
            full_text = await item.inner_text()
            lines = [l.strip() for l in full_text.split("\n") if l.strip()]
            print(f"\n=== ITEM {idx} ({len(lines)} lines) ===")
            for i, line in enumerate(lines):
                print(f"  [{i}] {line[:100]}")
            
            # Also dump HTML for rating area
            html = await item.inner_html()
            # Find rating-related snippets
            rating_html = re.findall(r'class="[^"]*[Rr]at[^"]*"[^>]*>[^<]*<', html)
            star_html = re.findall(r'(?:star|★|rating)[^>]*>[^<]{1,10}<', html, re.IGNORECASE)
            if rating_html:
                print(f"  RATING HTML: {rating_html[:3]}")
            if star_html:
                print(f"  STAR HTML: {star_html[:3]}")

        await browser.close()
        print("\nDONE")

asyncio.run(test())
