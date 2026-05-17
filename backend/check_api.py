import requests
res = requests.get('http://localhost:8000/api/v1/search?query=Watch&sort_by=price_asc')
data = res.json()
print('Total:', len(data.get('results', [])))
for item in data.get('results', []):
    print(f"{item.get('platform')} - {item.get('price')} - {item.get('title')[:30]}")
