import asyncio
from playwright.async_api import async_playwright
import random

STEALTH_SCRIPT = """
Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
window.chrome = { runtime: {} };
Object.defineProperty(navigator, 'languages', {get: () => ['en-IN', 'en']});
"""

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="msedge", 
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0"
        )
        page = await context.new_page()
        await page.add_init_script(STEALTH_SCRIPT)
        
        print("Testing Ajio with stealth + edge...")
        await page.goto("https://www.ajio.com/search/?text=sneakers", wait_until="domcontentloaded")
        await asyncio.sleep(3)
        print("Ajio title:", await page.title())
        
        await browser.close()

asyncio.run(main())
