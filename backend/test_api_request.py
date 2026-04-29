import urllib.request, json
try:
    print("Fetching dashboard data...")
    r = urllib.request.urlopen('http://localhost:5000/api/analytics/dashboard/complete')
    d = json.loads(r.read())
    print('success:', d.get('success'))
    print('kpis:', len(d.get('data',{}).get('kpis',[])))
    print('widgets:', len(d.get('data',{}).get('widgets',[])))
    print('schema:', d.get('data',{}).get('schema_summary',{}))
    for i, w in enumerate(d.get('data',{}).get('widgets',[])):
        print(f"  Widget {i}: {w['title']} ({w['type']}, {len(w.get('labels',[]))} labels)")
except Exception as e:
    print("Error:", e)
