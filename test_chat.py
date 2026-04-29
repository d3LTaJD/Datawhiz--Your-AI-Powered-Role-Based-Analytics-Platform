import urllib.request, json

payload = json.dumps({
    "query": "What are my worst performing products?",
    "context": {
        "total_revenue": 62800000,
        "total_customers": 4700,
        "top_products": [
            {"name": "Paper Craft Little Birdie", "sales": 80995},
            {"name": "Medium Ceramic Top Storage Jar", "sales": 78033},
            {"name": "Popcorn Holder", "sales": 56902}
        ],
        "bottom_products": [
            {"name": "Budget Widget A", "sales": 120},
            {"name": "Old Product B", "sales": 95},
            {"name": "Slow Mover C", "sales": 60}
        ]
    }
}).encode('utf-8')

req = urllib.request.Request(
    'http://localhost:5000/api/ai/chat',
    data=payload,
    headers={'Content-Type': 'application/json'},
    method='POST'
)

try:
    r = urllib.request.urlopen(req, timeout=120)
    data = json.loads(r.read())
    print("STATUS:", r.status)
    print("SUCCESS:", data.get('success'))
    print("TEXT:", data.get('response', {}).get('text', 'N/A'))
    print("CHART:", data.get('response', {}).get('chart_config'))
except Exception as e:
    print("ERROR:", e)
