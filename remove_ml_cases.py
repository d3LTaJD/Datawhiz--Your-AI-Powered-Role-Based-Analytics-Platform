import re

with open('business-analytics-dashboard.html', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove ML cases from runSelectedAnalysis switch
patterns = [
    r"case 'demand_forecasting':.*?break;",
    r"case 'churn_prediction':.*?break;",
    r"case 'customer_segmentation':.*?break;",
    r"case 'anomaly_detection':.*?break;",
    r"case 'recommendation_system':.*?break;",
    r"case 'market_basket_analysis':.*?break;",
    r"case 'customer_churn':.*?break;",
    r"case 'market_basket':.*?break;"
]

for p in patterns:
    content = re.sub(p, "", content, flags=re.DOTALL)

with open('business-analytics-dashboard.html', 'w', encoding='utf-8') as f:
    f.write(content)
print('Removed old ML cases')
