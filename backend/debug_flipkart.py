"""Debug Flipkart rating selectors"""
import asyncio, sys, os, re, random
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
        
        try:
            await page.wait_for_selector("div[data-id], a[data-id]", timeout=18000)
        except:
            print("No product cards found")
            await browser.close()
            return

        items = await page.query_selector_all("div[data-id], a[data-id]")
        print(f"Found {len(items)} items")

        for idx in range(min(3, len(items))):
            item = items[idx]
            print(f"\n=== ITEM {idx} ===")
            
            # Title
            title_el = await item.query_selector("a.atJtCj, a[title], div.KzDlHZ, a.WKTcLC")
            if title_el:
                title = await title_el.get_attribute("title") or (await title_el.inner_text()).strip()
                print(f"  Title: {title[:80]}")
            
            # Rating selectors
            for sel in ["div._3LWZlK", "span._2_R_DZ", "div.XQDdHH", "div.hGSR34", "span.Y1HWO0"]:
                el = await item.query_selector(sel)
                if el:
                    text = (await el.inner_text()).strip()
                    print(f"  Rating ({sel}): '{text}'")
            
            # Try all divs/spans that might contain rating-like text
            all_spans = await item.query_selector_all("span, div")
            for span in all_spans:
                text = (await span.inner_text()).strip()
                cls = (await span.get_attribute("class") or "").strip()
                # Match rating pattern: single number like "4.2" or "4.5"
                if re.match(r"^\d\.\d$", text):
                    print(f"  POTENTIAL RATING: class='{cls[:40]}' text='{text}'")

            # Full text for review count patterns
            full_text = await item.inner_text()
            # Look for patterns like "4.2 ★" or "4.2★" or "Ratings" or "Reviews"
            rating_patterns = re.findall(r"(\d\.\d)\s*[★✦]?", full_text)
            review_patterns = re.findall(r"([\d,]+)\s*(?:Ratings?|Reviews?|ratings?|reviews?)", full_text)
            if rating_patterns:
                print(f"  Text rating patterns: {rating_patterns}")
            if review_patterns:
                print(f"  Text review patterns: {review_patterns}")

        await browser.close()
        print("\nDONE")

asyncio.run(test())
