"""
Verify the fixed FlipkartScraper rating/review extraction.
"""
import asyncio, sys, os
from app.services.scrapers.flipkart import FlipkartScraper

# Setup for Windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

async def test():
    scraper = FlipkartScraper()
    print("Testing 'iPhone' (Electronics Layout)...")
    results = await scraper.scrape("iPhone")
    
    if not results:
        print("No results found.")
        return

    print(f"Found {len(results)} products.")
    for i, p in enumerate(results[:5]):
        print(f"\n--- Product {i} ---")
        print(f"Title:  {p['title']}")
        print(f"Rating: {p['rating']}")
        print(f"Reviews: {p['review_count']}")
        print(f"Price:  {p['current_price']}")

    print("\nTesting 'Nike Shoes' (Fashion Layout)...")
    results_fashion = await scraper.scrape("Nike Shoes")
    for i, p in enumerate(results_fashion[:5]):
        print(f"\n--- Product {i} ---")
        print(f"Title:  {p['title']}")
        print(f"Rating: {p['rating']}")
        print(f"Reviews: {p['review_count']}")

asyncio.run(test())
