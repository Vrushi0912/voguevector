import json
data = json.load(open('test_v3.json', 'r', encoding='utf-8-sig'))
print(f"Status: {data['status']}")
print(f"Total: {data['total']}")
print(f"Platforms found: {data.get('filters', {}).get('platforms', [])}")
print(f"Brands found: {data.get('filters', {}).get('brands', [])}")
print()
for i, p in enumerate(data['results'][:10]):
    title = p.get('title', '')[:55]
    plat = p.get('platform', '?')
    price = p.get('price', 0)
    orig = p.get('originalPrice', 0)
    disc = p.get('discount', 0)
    rating = p.get('rating', 0)
    reviews = p.get('reviews', 0)
    ai = p.get('aiScore', 0)
    img = p.get('image', '')[:30] if p.get('image') else 'NONE'
    platforms = list(p.get('prices_by_platform', {}).keys())
    print(f"{i+1}. [{plat:8}] {title}")
    print(f"   Rs.{price} (MRP {orig}, {disc}% off) | R:{rating} Rev:{reviews} AI:{ai}")
    print(f"   img: {img}... | platforms: {platforms}")
    print()
