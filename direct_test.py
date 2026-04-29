import sys
sys.path.insert(0, 'd:/new datawhiz_project/backend')
from app.core.ai_handler import generate_ai_chat_response

context = {
    "top_products": [{"name": "A", "sales": 100}, {"name": "B", "sales": 90}],
    "bottom_products": [{"name": "Y", "sales": 10}, {"name": "Z", "sales": 5}],
    "geographic_data": {"US": 50, "UK": 30},
    "customer_segments": {"High": 100, "Low": 200},
    "total_revenue": 1000,
    "total_profit": 500,
    "total_customers": 100,
    "avg_order_value": 10
}

response = generate_ai_chat_response("What are my highest sales items? show me as pie chart", context)
print("\nFINAL RESULT:", response)
