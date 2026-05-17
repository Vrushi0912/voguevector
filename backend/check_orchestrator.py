import asyncio
from app.services.scrapers.orchestrator import run_all_scrapers
async def test():
    items = await run_all_scrapers('Watch')
    for item in items:
        print(f"{item.get('title')[:30]} - {item.get('platform')} - {item.get('price')}")
if __name__ == '__main__':
    asyncio.run(test())
