import sys
import time
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.getcwd(), 'backend'))

from app.core import ai_handler

print("Initializing AI...")
ai_handler.initialize_ai()

# Wait for a bit for the thread to start and load
print("Waiting for model to be ready (up to 60s)...")
for i in range(60):
    status = ai_handler.get_model_status()
    if status['ready']:
        print("\nModel is READY!")
        break
    if status['error']:
        print(f"\nModel Error: {status['error']}")
        break
    sys.stdout.write('.')
    sys.stdout.flush()
    time.sleep(1)

if not ai_handler.get_model_status()['ready']:
    print("\nModel failed to load in time.")
    sys.exit(1)

context = {
    "total_revenue": 1000,
    "total_profit": 500,
    "total_customers": 100,
    "top_products": [{"name": "Item A", "sales": 50}],
    "bottom_products": [{"name": "Item Z", "sales": 2}],
    "geographic_data": {"USA": 80, "Canada": 20},
    "customer_segments": {"Corporate": 60, "SME": 40}
}

print("\nTesting Query: 'Give me a pie chart of countries'")
result = ai_handler.generate_ai_chat_response("Give me a pie chart of countries", context)
print("\nRESULT:")
import json
print(json.dumps(result, indent=2))
