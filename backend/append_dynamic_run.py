import pandas as pd
import numpy as np

with open('backend/app/api/analytics_routes.py', 'a', encoding='utf-8') as f:
    f.write("""

@analytics_bp.route('/dynamic-run', methods=['POST'])
def dynamic_run_analysis():
    \"\"\"
    Universal execution engine for dynamic capabilities.
    Executes standard operations based on analysis ID.
    \"\"\"
    try:
        data = request.get_json()
        analysis_id = data.get('analysis_id')
        
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No data found'}), 404
            
        semantics = infer_column_semantics(df.copy())
        result_data = []
        labels = []
        chart_type = 'bar'
        title = analysis_id.replace('_', ' ').title()
        
        # Determine the best columns to use
        num_col = semantics['numeric'][0] if semantics.get('numeric') else None
        monetary_col = semantics['monetary'][0] if semantics.get('monetary') else num_col
        cat_col = semantics['categorical'][0] if semantics.get('categorical') else None
        date_col = semantics['date'][0] if semantics.get('date') else None
        
        # --- SALES & REVENUE ---
        if analysis_id == 'total_revenue' and monetary_col:
            val = float(df[monetary_col].sum())
            return jsonify({'success': True, 'type': 'kpi', 'title': 'Total Revenue', 'value': f"${val:,.2f}"})
        elif analysis_id == 'avg_order_value' and monetary_col:
            val = float(df[monetary_col].mean())
            return jsonify({'success': True, 'type': 'kpi', 'title': 'Avg Order Value', 'value': f"${val:,.2f}"})
        elif analysis_id == 'revenue_growth' and monetary_col and date_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col])
            monthly = df.groupby(df[date_col].dt.to_period('M'))[monetary_col].sum().reset_index()
            monthly[date_col] = monthly[date_col].astype(str)
            labels = monthly[date_col].tolist()
            result_data = monthly[monetary_col].tolist()
            chart_type = 'line'
        elif analysis_id == 'revenue_trends' and monetary_col and date_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col])
            daily = df.groupby(df[date_col].dt.date)[monetary_col].sum().reset_index()
            labels = [str(x) for x in daily[date_col].tolist()]
            result_data = daily[monetary_col].tolist()
            chart_type = 'line'
            
        # --- HR & EMPLOYEE ---
        elif analysis_id == 'salary_distribution' and monetary_col:
            import numpy as np
            counts, bins = np.histogram(df[monetary_col].dropna(), bins=10)
            labels = [f"${int(bins[i])} - ${int(bins[i+1])}" for i in range(len(bins)-1)]
            result_data = counts.tolist()
            chart_type = 'bar'
        elif analysis_id == 'department_headcount' and cat_col:
            counts = df[cat_col].value_counts().head(10)
            labels = counts.index.astype(str).tolist()
            result_data = counts.values.tolist()
            chart_type = 'pie'
            
        # --- PRODUCT ---
        elif analysis_id == 'top_products' and cat_col and monetary_col:
            top = df.groupby(cat_col)[monetary_col].sum().nlargest(10)
            labels = top.index.astype(str).tolist()
            result_data = top.values.tolist()
            chart_type = 'bar'
        elif analysis_id == 'category_analysis' and cat_col:
            counts = df[cat_col].value_counts().head(10)
            labels = counts.index.astype(str).tolist()
            result_data = counts.values.tolist()
            chart_type = 'doughnut'
            
        # --- EDA Fallback ---
        elif analysis_id == 'data_overview':
            return jsonify({'success': True, 'type': 'table', 'title': 'Data Overview', 'data': df.describe().round(2).to_dict()})
        else:
            # Generic fallback for unhandled types
            if cat_col and num_col:
                top = df.groupby(cat_col)[num_col].mean().nlargest(10)
                labels = top.index.astype(str).tolist()
                result_data = top.values.tolist()
                chart_type = 'bar'
                title = f"Generic {title} Analysis"
            else:
                return jsonify({'error': f'Insufficient data types for {analysis_id}'}), 400

        return jsonify({
            'success': True,
            'type': 'chart',
            'chart_type': chart_type,
            'title': title,
            'labels': labels,
            'data': result_data
        })
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500
""")
