import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.firefox.launch(headless=True)
        page = await browser.new_page()
        print("Testing Ajio with Firefox...")
        await page.goto("https://www.ajio.com/search/?text=sneakers")
        await asyncio.sleep(2)
        print("Ajio title:", await page.title())
        await browser.close()

asyncio.run(main())
