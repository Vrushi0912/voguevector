import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="msedge", 
            headless=False,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        context = await browser.new_context()
        page = await context.new_page()
        
        print("Testing Ajio headful...")
        await page.goto("https://www.ajio.com/search/?text=sneakers")
        await asyncio.sleep(2)
        print("Ajio title:", await page.title())
        
        await browser.close()

asyncio.run(main())
