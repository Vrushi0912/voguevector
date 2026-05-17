"""
Verify the extremely aggressive FlipkartScraper rating/review extraction.
"""
import asyncio, sys, os
from app.services.scrapers.flipkart import FlipkartScraper

# Setup for Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

async def test():
    scraper = FlipkartScraper()
    
    queries = ["iPhone", "boat earphones", "Casio G-Shock Watch"]
    
    for query in queries:
        print(f"\n{'='*50}\nTesting '{query}'...")
        results = await scraper.scrape(query)
        print(f"Found {len(results)} products for '{query}'.")
        for i, p in enumerate(results[:3]):
            print(f"\n--- {query} Product {i} ---")
            print(f"Title:  {p['title']}")
            print(f"Rating: {p['rating']}")
            print(f"Reviews: {p['review_count']}")

asyncio.run(test())
