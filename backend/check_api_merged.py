import requests
res = requests.get('http://localhost:8000/api/v1/search?query=Watch&sort_by=price_asc')
data = res.json()
print('Total:', len(data.get('results', [])))
for item in data.get('results', []):
    platforms = list(item.get('prices_by_platform', {}).keys())
    print(f"{item.get('title')[:30]} -> Primary: {item.get('platform')}, Merged: {platforms}")
