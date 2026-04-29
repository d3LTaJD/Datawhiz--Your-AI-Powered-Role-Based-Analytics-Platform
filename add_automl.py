import re

with open('backend/app/api/analytics_routes.py', 'r', encoding='utf-8') as f:
    content = f.read()

automl_helper = """
def select_ml_features(df, numeric_cols, max_features=3):
    \"\"\"
    AutoML Feature Selection:
    1. Removes columns with zero or near-zero variance.
    2. Drops highly correlated features to prevent multicollinearity.
    3. Returns the top dynamically selected columns.
    \"\"\"
    import pandas as pd
    import numpy as np
    
    if not numeric_cols: return []
    
    df_clean = df[numeric_cols].dropna()
    if len(df_clean) < 10: return numeric_cols[:max_features]
    
    # 1. Drop low variance
    variances = df_clean.var()
    valid_cols = variances[variances > 1e-4].index.tolist()
    if not valid_cols: return numeric_cols[:max_features]
    
    df_clean = df_clean[valid_cols]
    
    # 2. Filter highly correlated columns
    corr_matrix = df_clean.corr().abs()
    upper_tri = corr_matrix.where(np.triu(np.ones(corr_matrix.shape), k=1).astype(bool))
    to_drop = [column for column in upper_tri.columns if any(upper_tri[column] > 0.85)]
    
    final_cols = [c for c in valid_cols if c not in to_drop]
    
    if len(final_cols) == 0:
        final_cols = valid_cols
        
    return final_cols[:max_features]

@analytics_bp.route('/dynamic-run', methods=['POST'])
"""

# Replace the def of dynamic_run_analysis to insert helper before it
content = content.replace("@analytics_bp.route('/dynamic-run', methods=['POST'])", automl_helper)


old_ml_block = """        # --- MACHINE LEARNING ---
        elif analysis_id == 'customer_segmentation' and num_col and len(semantics['numeric']) >= 2:
            from sklearn.cluster import KMeans
            from sklearn.preprocessing import StandardScaler
            features = df[semantics['numeric'][:3]].dropna()
            if len(features) > 10:
                scaler = StandardScaler()
                scaled_features = scaler.fit_transform(features)
                kmeans = KMeans(n_clusters=3, random_state=42)
                clusters = kmeans.fit_predict(scaled_features)
                
                # Count points per cluster
                unique, counts = np.unique(clusters, return_counts=True)
                labels = [f"Segment {i+1}" for i in unique]
                result_data = counts.tolist()
                chart_type = 'pie'
                title = "Customer Segments"
            else:
                return jsonify({'error': 'Not enough data for segmentation'}), 400
                
        elif analysis_id == 'anomaly_detection' and num_col:
            from sklearn.ensemble import IsolationForest
            features = df[[num_col]].dropna()
            if len(features) > 20:
                iso = IsolationForest(contamination=0.05, random_state=42)
                preds = iso.fit_predict(features)
                anomalies = len(preds[preds == -1])
                normal = len(preds[preds == 1])
                labels = ['Normal', 'Anomalous']
                result_data = [normal, anomalies]
                chart_type = 'doughnut'
            else:
                return jsonify({'error': 'Not enough data for anomaly detection'}), 400"""

new_ml_block = """        # --- MACHINE LEARNING ---
        elif analysis_id == 'customer_segmentation' and len(semantics.get('numeric', [])) >= 2:
            from sklearn.cluster import KMeans
            from sklearn.preprocessing import StandardScaler
            
            # AutoML Feature Selection
            best_features = select_ml_features(df, semantics['numeric'], max_features=4)
            features = df[best_features].dropna()
            
            if len(features) > 10 and len(best_features) >= 2:
                scaler = StandardScaler()
                scaled_features = scaler.fit_transform(features)
                kmeans = KMeans(n_clusters=3, random_state=42)
                clusters = kmeans.fit_predict(scaled_features)
                
                import numpy as np
                unique, counts = np.unique(clusters, return_counts=True)
                labels = [f"Segment {i+1} (n={counts[i]})" for i in unique]
                result_data = counts.tolist()
                chart_type = 'pie'
                title = "AutoML Customer Segments"
            else:
                return jsonify({'error': 'Not enough variable variance for segmentation'}), 400
                
        elif analysis_id == 'anomaly_detection' and len(semantics.get('numeric', [])) >= 1:
            from sklearn.ensemble import IsolationForest
            from sklearn.preprocessing import StandardScaler
            
            # AutoML Feature Selection
            best_features = select_ml_features(df, semantics['numeric'], max_features=3)
            features = df[best_features].dropna()
            
            if len(features) > 20:
                scaler = StandardScaler()
                scaled_features = scaler.fit_transform(features)
                iso = IsolationForest(contamination=0.05, random_state=42)
                preds = iso.fit_predict(scaled_features)
                anomalies = len(preds[preds == -1])
                normal = len(preds[preds == 1])
                labels = ['Normal Data', 'Anomalies Detected']
                result_data = [normal, anomalies]
                chart_type = 'doughnut'
                title = "AutoML Anomaly Detection"
            else:
                return jsonify({'error': 'Not enough data for anomaly detection'}), 400"""

content = content.replace(old_ml_block, new_ml_block)

with open('backend/app/api/analytics_routes.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("Added AutoML Feature Selection")
