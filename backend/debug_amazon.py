"""Quick debug script to test Amazon title extraction"""
import asyncio
import sys
import re
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from playwright.async_api import async_playwright

STEALTH_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
window.chrome = { runtime: {} };
"""

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-blink-features=AutomationControlled"])
        ctx = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.6422.112 Safari/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="en-IN",
        )
        page = await ctx.new_page()
        await page.add_init_script(STEALTH_SCRIPT)
        await page.goto("https://www.amazon.in/s?k=Nike+Shoes", timeout=35000, wait_until="domcontentloaded")
        
        try:
            await page.wait_for_selector("[data-component-type='s-search-result']", timeout=18000)
        except:
            print("CAPTCHA or no results")
            await browser.close()
            return

        items = await page.query_selector_all("[data-component-type='s-search-result']")
        print(f"Found {len(items)} items")
        
        for i, item in enumerate(items[:5]):
            print(f"\n--- Item {i+1} ---")
            # Test h2 full text
            h2 = await item.query_selector("h2")
            if h2:
                h2_text = (await h2.inner_text()).strip()
                print(f"  h2 inner_text: '{h2_text[:100]}'")
            
            # Test h2 a link
            h2_link = await item.query_selector("h2 a.a-link-normal")
            if h2_link:
                link_text = (await h2_link.inner_text()).strip()
                link_title = (await h2_link.get_attribute("title") or "").strip()
                print(f"  h2 a inner_text: '{link_text[:100]}'")
                print(f"  h2 a title attr: '{link_title[:100]}'")
            
            # Test span
            span = await item.query_selector("h2 span.a-text-normal")
            if span:
                span_text = (await span.inner_text()).strip()
                print(f"  span.a-text-normal: '{span_text[:100]}'")

        await browser.close()
        print("\nDONE")

asyncio.run(test())
