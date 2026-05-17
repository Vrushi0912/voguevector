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
    print(f"Found {len(results)} products for 'iPhone'.")
    for i, p in enumerate(results[:3]):
        print(f"\n--- iPhone Product {i} ---")
        print(f"Title:  {p['title']}")
        print(f"Rating: {p['rating']}")
        print(f"Reviews: {p['review_count']}")

    print("\n" + "="*50 + "\n")

    print("Testing 'Nike Shoes' (Fashion Layout)...")
    results_fashion = await scraper.scrape("Nike Shoes")
    print(f"Found {len(results_fashion)} products for 'Nike Shoes'.")
    for i, p in enumerate(results_fashion[:3]):
        print(f"\n--- Fashion Product {i} ---")
        print(f"Title:  {p['title']}")
        print(f"Rating: {p['rating']}")
        print(f"Reviews: {p['review_count']}")

asyncio.run(test())
