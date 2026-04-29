with open('backend/app/api/analytics_routes.py', 'a', encoding='utf-8') as f:
    f.write("""

@analytics_bp.route('/capabilities', methods=['GET'])
def get_dynamic_capabilities():
    \"\"\"
    Dynamically discover all supported analysis modules based on the uploaded dataset.
    This intelligently enables/disables sections like HR, Sales, Forecasting, etc.
    \"\"\"
    try:
        print("[INFO] Discovering dynamic capabilities...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No data found. Please upload a file first.'}), 404
            
        semantics = infer_column_semantics(df.copy())
        
        # Determine dataset properties
        has_monetary = len(semantics.get('monetary', [])) > 0
        has_quantity = len([c for c in df.columns if 'quant' in str(c).lower() or 'qty' in str(c).lower()]) > 0
        has_date = len(semantics.get('date', [])) > 0
        has_entity = len(semantics.get('entity_id', [])) > 0
        
        has_hr_keywords = any(kw in str(c).lower() for c in df.columns for kw in ['salary', 'department', 'role', 'employee', 'title', 'attrition'])
        has_sales_keywords = any(kw in str(c).lower() for c in df.columns for kw in ['price', 'revenue', 'sales', 'order', 'profit'])
        has_customer_keywords = any(kw in str(c).lower() for c in df.columns for kw in ['customer', 'client', 'user'])
        has_product_keywords = any(kw in str(c).lower() for c in df.columns for kw in ['product', 'item', 'category', 'sku'])
        
        categories = []
        
        # 1. EDA (Always available)
        categories.append({
            "id": "eda",
            "title": "Exploratory Data Analysis (EDA)",
            "icon": "🔍",
            "items": [
                {"id": "data_overview", "title": "Data Overview", "desc": "Basic statistics and dataset structure", "icon": "📊"},
                {"id": "distribution_analysis", "title": "Distribution Analysis", "desc": "Histograms for all numerical features", "icon": "📈"},
                {"id": "correlation_matrix", "title": "Correlation Matrix", "desc": "Deep relationship mapping between variables", "icon": "🔗"},
                {"id": "missing_data_analysis", "title": "Missing Data Analysis", "desc": "Null value distribution maps", "icon": "📋"},
                {"id": "box_plots", "title": "Box Plots", "desc": "Quartile analysis and outlier visualization", "icon": "📦"},
                {"id": "scatter_plots", "title": "Scatter Plots", "desc": "Cross-variable relationship patterns", "icon": "🎯"},
                {"id": "categorical_analysis", "title": "Categorical Frequency", "desc": "Bar charts for text-based categories", "icon": "📊"}
            ]
        })
        if has_date:
            categories[0]['items'].append({"id": "time_series_analysis", "title": "Time Series Profiling", "desc": "Temporal trends over time", "icon": "⏰"})

        # 2. Advanced / ML (Always available but adapts)
        ml_items = [
            {"id": "anomaly_detection", "title": "Generic Anomaly Detection", "desc": "Find outliers in numeric data", "icon": "🔎"},
            {"id": "customer_segmentation", "title": "Data Segmentation", "desc": "K-Means clustering to group similar rows", "icon": "🧩"},
            {"id": "churn_prediction", "title": "Target Classification", "desc": "Predict categories using Machine Learning", "icon": "🚪"}
        ]
        if has_date and len(semantics.get('numeric', [])) > 0:
            ml_items.append({"id": "demand_forecasting", "title": "Time-Series Forecasting", "desc": "Future predictions (ARIMA/Prophet)", "icon": "📈"})
            
        categories.append({
            "id": "ml",
            "title": "Predictive Models",
            "icon": "🧠",
            "items": ml_items
        })
        
        # 3. Sales & Revenue
        if has_sales_keywords or (has_monetary and has_quantity):
            categories.append({
                "id": "revenue",
                "title": "Revenue & Sales Analysis",
                "icon": "💵",
                "items": [
                    {"id": "total_revenue", "title": "Total Revenue", "desc": "Sum of all monetary transactions", "icon": "💰"},
                    {"id": "avg_order_value", "title": "Average Order Value (AOV)", "desc": "Revenue divided by transactions", "icon": "🧮"},
                    {"id": "revenue_growth", "title": "Revenue Growth Rates", "desc": "MoM and YoY growth trends", "icon": "📈"},
                    {"id": "revenue_volatility", "title": "Revenue Volatility", "desc": "Variability and stability over time", "icon": "📉"}
                ]
            })
            if has_date:
                categories[-1]['items'].append({"id": "revenue_trends", "title": "Revenue Trends", "desc": "Daily/Weekly/Monthly time-series", "icon": "📊"})
                categories[-1]['items'].append({"id": "seasonal_analysis", "title": "Seasonal Analysis", "desc": "Seasonality effects and cycles", "icon": "📆"})
                categories[-1]['items'].append({"id": "peak_periods", "title": "Peak Periods", "desc": "Identify high and low demand windows", "icon": "⏰"})

        # 4. Customer Analytics
        if has_customer_keywords or has_entity:
            categories.append({
                "id": "customer",
                "title": "Customer Analytics",
                "icon": "👥",
                "items": [
                    {"id": "rfm_analysis", "title": "RFM Analysis", "desc": "Recency, Frequency, Monetary segments", "icon": "🔖"},
                    {"id": "customer_clv", "title": "Lifetime Value (CLV)", "desc": "Projected value across lifecycle", "icon": "💎"},
                    {"id": "customer_geo", "title": "Geographic Analysis", "desc": "Distribution and clusters by region", "icon": "🗺️"},
                    {"id": "customer_churn", "title": "Churn Prediction", "desc": "At-risk customers and factors", "icon": "⚠️"}
                ]
            })
            
        # 5. Product & Inventory
        if has_product_keywords:
            categories.append({
                "id": "product",
                "title": "Product Performance",
                "icon": "📦",
                "items": [
                    {"id": "top_products", "title": "Top Products", "desc": "Best performers by value", "icon": "🏆"},
                    {"id": "category_analysis", "title": "Category Analysis", "desc": "Breakdown by product categories", "icon": "🗂️"},
                    {"id": "cross_selling", "title": "Cross-selling", "desc": "Frequently bought together items", "icon": "➕"},
                    {"id": "market_basket", "title": "Market Basket Analysis", "desc": "Association rules and affinities", "icon": "🧺"}
                ]
            })
            
        # 6. HR & Employee
        if has_hr_keywords:
            categories.append({
                "id": "hr",
                "title": "HR & Employee Analytics",
                "icon": "👔",
                "items": [
                    {"id": "salary_distribution", "title": "Salary Benchmarking", "desc": "Distribution of employee salaries", "icon": "💵"},
                    {"id": "department_headcount", "title": "Headcount by Department", "desc": "Employee distribution across teams", "icon": "🏢"},
                    {"id": "attrition_risk", "title": "Attrition Risk Profiling", "desc": "Identify factors causing turnover", "icon": "⚠️"},
                    {"id": "compensation_equity", "title": "Compensation Equity", "desc": "Pay gaps and salary fairness", "icon": "⚖️"}
                ]
            })

        print(f"[SUCCESS] Capabilities discovered: {len(categories)} categories")
        return jsonify({
            'success': True,
            'categories': categories
        })
        
    except Exception as e:
        import traceback
        print(f"[ERROR] Error determining capabilities: {e}")
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500
""")
