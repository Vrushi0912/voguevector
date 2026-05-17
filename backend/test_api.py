import httpx
import asyncio
import sys

BASE_URL = "http://localhost:8000/api/v1"

async def test_search():
    print("Testing /search endpoint...")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/search?query=shirt")
        assert response.status_code == 200
        data = response.json()
        print(f"✅ Search successful. Found {len(data)} results.")
        return data

async def test_compare(products):
    print("Testing POST /intelligence/compare endpoint...")
    async with httpx.AsyncClient() as client:
        # Pydantic models expect lists of objects
        payload = {"products": products}
        response = await client.post(f"{BASE_URL}/intelligence/compare", json=payload)
        assert response.status_code == 200
        data = response.json()
        print(f"✅ Comparison successful. Best Value assigned to: {data[0]['title']}")

async def test_outfit():
    print("Testing /intelligence/outfit/recommend endpoint...")
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/intelligence/outfit/recommend?user_budget=150&occasion=Party&style_preference=Chic")
        assert response.status_code == 200
        data = response.json()
        print(f"✅ Outfit recommendation successful. Bundle Cost: ${data['bundle_cost']}")

async def run_all():
    try:
        products = await test_search()
        await test_compare(products)
        await test_outfit()
        print("\nAll Backend API Functionality Tests Passed! 🚀")
    except Exception as e:
        print(f"❌ Test Failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(run_all())
