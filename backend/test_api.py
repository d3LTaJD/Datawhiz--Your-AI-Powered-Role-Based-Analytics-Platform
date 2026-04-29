import sys
sys.path.insert(0, '.')
from app import create_app

app = create_app()
with app.app_context():
    rules = sorted([rule.rule for rule in app.url_map.iter_rules()])
    dashboard_routes = [r for r in rules if 'dashboard' in r]
    print(f"Total routes: {len(rules)}")
    print(f"Dashboard routes: {dashboard_routes}")
    if not dashboard_routes:
        print("NO dashboard routes found!")
        # print all analytics routes
        analytics_routes = [r for r in rules if 'analytics' in r]
        print(f"Analytics routes ({len(analytics_routes)}):")
        for r in analytics_routes[:20]:
            print(f"  {r}")
