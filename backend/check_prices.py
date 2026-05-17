import asyncio
from app.services.scrapers.flipkart import FlipkartScraper
async def test():
    scraper = FlipkartScraper()
    items = await scraper.scrape('Watch')
    for item in items[:15]:
        print(f"{item.get('title')[:30]} - {item.get('current_price')}")
asyncio.run(test())
