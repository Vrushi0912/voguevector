"""Debug: dump Amazon search result card HTML to see full structure"""
import asyncio
import sys
import os
os.environ["PYTHONUTF8"] = "1"
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except: pass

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
        
        # Dump first 3 items
        for idx in range(min(3, len(items))):
            item = items[idx]
            print(f"\n=== ITEM {idx} ===")
            
            # Full text
            full_text = await item.inner_text()
            lines = [l.strip() for l in full_text.split("\n") if l.strip()]
            print(f"Lines ({len(lines)}):")
            for i, line in enumerate(lines[:12]):
                print(f"  [{i}] {line[:120]}")
            
            # aria-label on links
            all_links = await item.query_selector_all("a[href*='/dp/']")
            for link in all_links[:3]:
                aria = (await link.get_attribute("aria-label") or "").strip()
                text = (await link.inner_text()).strip()
                if aria:
                    print(f"  LINK aria-label: {aria[:120]}")
                if text and len(text) > 5:
                    print(f"  LINK text: {text[:120]}")

        await browser.close()
        print("\nDONE")

asyncio.run(test())
