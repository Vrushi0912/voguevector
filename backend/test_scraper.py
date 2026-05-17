import asyncio
import sys

from app.services.scrapers.flipkart import FlipkartScraper
from loguru import logger

logger.remove()

async def test():
    scraper = FlipkartScraper()
    res = await scraper.scrape("Mobiles")
    for item in res[:5]:
        title = item.get('title', '').encode('ascii', 'ignore').decode()
        print(f"{title} -> Rating: {item.get('rating')}, Reviews: {item.get('review_count')}")

if __name__ == "__main__":
    asyncio.run(test())
