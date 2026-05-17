import asyncio
from playwright.async_api import async_playwright

async def dump_html(url, filename, timeout=30000):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        try:
            await page.goto(url, timeout=timeout)
            await asyncio.sleep(3)
            html = await page.content()
            with open(filename, "w", encoding="utf-8") as f:
                f.write(html)
            print(f"Dumped {url} to {filename} (length: {len(html)})")
        except Exception as e:
            print(f"Failed {url}: {e}")
        finally:
            await browser.close()

async def main():
    await dump_html("https://www.meesho.com/search?q=sneakers", "meesho_dump.html")
    await dump_html("https://www.ajio.com/search/?text=sneakers", "ajio_dump.html")
    await dump_html("https://www.myntra.com/sneakers?rawQuery=sneakers", "myntra_dump.html", 35000)

asyncio.run(main())
