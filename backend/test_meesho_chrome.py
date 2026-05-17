import asyncio
from playwright.async_api import async_playwright

async def run():
    async with async_playwright() as p:
        browser = await p.chromium.launch(channel='chrome', headless=True)
        page = await browser.new_page()
        await page.goto('https://www.meesho.com/search?q=sneakers')
        print(await page.title())
        await browser.close()

asyncio.run(run())
