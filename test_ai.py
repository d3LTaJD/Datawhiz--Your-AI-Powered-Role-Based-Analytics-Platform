import urllib.request
import json

url = "http://localhost:5000/api/ai/chat"
payload = {
    "query": "show me top 5 worst performing product and top 5 best performing product in bar graph and give detail info about it",
    "context": {
        "top_products": [{"name": "A", "sales": 100}, {"name": "B", "sales": 90}],
        "bottom_products": [{"name": "Y", "sales": 10}, {"name": "Z", "sales": 5}],
        "geographic_data": {"US": 50, "UK": 30},
        "customer_segments": {"High": 100, "Low": 200},
        "total_revenue": 1000,
        "total_profit": 500,
        "total_customers": 100,
        "avg_order_value": 10
    }
}

req = urllib.request.Request(url)
req.add_header('Content-Type', 'application/json')
jsondata = json.dumps(payload).encode('utf-8')
req.add_header('Content-Length', len(jsondata))

try:
    response = urllib.request.urlopen(req, jsondata)
    res_body = response.read()
    print("Status:", response.status)
    print("Response:", res_body.decode('utf-8'))
except Exception as e:
    print("Error:", e)
