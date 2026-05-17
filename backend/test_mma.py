import asyncio
from app.services.scrapers.myntra import MyntraScraper
from app.services.scrapers.meesho import MeeshoScraper
from app.services.scrapers.ajio import AjioScraper
from loguru import logger
import sys

async def test_scraper(scraper_cls, query):
    scraper = scraper_cls()
    logger.info(f"Testing {scraper.platform_name} for '{query}'...")
    try:
        results = await scraper.scrape(query)
        logger.info(f"Found {len(results)} results from {scraper.platform_name}")
        for res in results[:2]:
            logger.info(f"  - {res.get('title')} | Rs.{res.get('current_price')} | {res.get('platform')}")
        return scraper.platform_name, len(results)
    except Exception as e:
        logger.error(f"Error testing {scraper.platform_name}: {e}")
        return scraper.platform_name, 0

async def main():
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    queries = ["sneakers", "jackets"]
    for query in queries:
        logger.info(f"--- Query: {query} ---")
        await asyncio.gather(
            test_scraper(MyntraScraper, query),
            test_scraper(MeeshoScraper, query),
            test_scraper(AjioScraper, query)
        )

if __name__ == "__main__":
    asyncio.run(main())
