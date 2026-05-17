import asyncio
from playwright.async_api import async_playwright
import random

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="msedge", 
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled"
            ]
        )
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0"
        )
        page = await context.new_page()
        print("Testing Ajio...")
        await page.goto("https://www.ajio.com/search/?text=sneakers")
        await asyncio.sleep(2)
        print("Ajio title:", await page.title())
        
        print("Testing Myntra...")
        await page.goto("https://www.myntra.com/sneakers?rawQuery=sneakers")
        await asyncio.sleep(2)
        print("Myntra title:", await page.title())
        
        await browser.close()

asyncio.run(main())
