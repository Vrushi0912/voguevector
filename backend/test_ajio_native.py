import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="msedge", 
            headless=True,
            args=["--no-sandbox", "--disable-blink-features=AutomationControlled"]
        )
        # Empty context so it uses native UA
        context = await browser.new_context()
        page = await context.new_page()
        
        print("Testing Ajio without custom UA...")
        await page.goto("https://www.ajio.com/search/?text=sneakers")
        await asyncio.sleep(3)
        print("Ajio title:", await page.title())
        print("Content length:", len(await page.content()))
        
        await browser.close()

asyncio.run(main())
