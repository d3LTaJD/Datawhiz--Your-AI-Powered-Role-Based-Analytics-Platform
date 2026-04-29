import urllib.request, json

# Test that /api/ai/chat returns 200, not 404
req = urllib.request.Request(
    'http://localhost:5000/api/ai/chat',
    data=json.dumps({"query": "test", "context": {"total_revenue": 1000, "total_customers": 100, "top_products": [], "bottom_products": []}}).encode(),
    headers={'Content-Type': 'application/json'},
    method='POST'
)
try:
    r = urllib.request.urlopen(req, timeout=60)
    print("CHAT ROUTE STATUS:", r.status, "- ROUTE IS REGISTERED OK!")
except urllib.error.HTTPError as e:
    print("HTTP ERROR:", e.code, e.reason)
    if e.code == 404:
        print("ROUTE NOT FOUND - Flask hasn't reloaded yet or route registration failed.")
except Exception as e:
    print("ERROR:", e)
