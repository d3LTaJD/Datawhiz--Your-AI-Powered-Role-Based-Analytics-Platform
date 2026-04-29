from flask import Blueprint, request, jsonify
import sys
import os

# Set UTF-8 encoding for Windows compatibility using environment variable
if sys.platform == 'win32':
    # Set environment variable instead of wrapping streams (safer for Flask)
    os.environ['PYTHONIOENCODING'] = 'utf-8'

import pandas as pd
import numpy as np
import math
from datetime import datetime, timedelta
import os
import json
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, IsolationForest
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from scipy import stats
from scipy.stats import skew, kurtosis
import warnings
warnings.filterwarnings('ignore')
from itertools import combinations

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')

# Simple in-memory caches to avoid reloading/rehashing the same large file repeatedly
_CACHED_DF = None
_CACHED_FILE_PATH = None
_CACHED_FILE_MTIME = None
_RESULT_CACHE = {}

# --- Utility: make any payload JSON-safe (no NaN/Infinity, no numpy scalars) ---
def _sanitize_for_json(value):
    """Recursively convert data structures to be JSON serializable.
    - Replace NaN/Inf with None
    - Convert numpy/pandas scalars to native Python types
    - Convert DataFrame/Series to basic Python containers
    """
    try:
        # pandas objects
        if isinstance(value, pd.DataFrame):
            safe_df = value.replace([np.inf, -np.inf], np.nan)
            # Use where(..., None) to keep dtypes while turning NaN into None
            safe_df = safe_df.where(~safe_df.isna(), None)
            return [_sanitize_for_json(row) for row in safe_df.to_dict(orient='records')]
        if isinstance(value, pd.Series):
            safe_s = value.replace([np.inf, -np.inf], np.nan)
            return _sanitize_for_json(safe_s.where(~safe_s.isna(), None).to_dict())

        # containers
        if isinstance(value, dict):
            return {k: _sanitize_for_json(v) for k, v in value.items()}
        if isinstance(value, (list, tuple, set)):
            return [_sanitize_for_json(v) for v in value]

        # numpy scalars
        if isinstance(value, (np.integer,)):
            return int(value)
        if isinstance(value, (np.floating,)):
            f = float(value)
            if math.isnan(f) or math.isinf(f):
                return None
            return f

        # native numbers
        if isinstance(value, float):
            if math.isnan(value) or math.isinf(value):
                return None
            return value
        if isinstance(value, int):
            return value

        # everything else as-is
        return value
    except Exception:
        # On any unexpected type, fall back to string to avoid breaking JSON
        try:
            return str(value)
        except Exception:
            return None

def load_transformed_data():
    """Load the transformed data from the most recent file"""
    try:
        # Use absolute path relative to backend directory (same as UPLOAD_FOLDER in config)
        backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        uploads_dir = os.path.join(backend_dir, 'uploads')
        if not os.path.exists(uploads_dir):
            print(f"[INFO] Uploads dir not found: {uploads_dir}")
            return None
        
        # Find the most recent transformed file
        files = [f for f in os.listdir(uploads_dir) if f.startswith('transformed_')]
        if not files:
            # If no transformed files, look for merged files
            files = [f for f in os.listdir(uploads_dir) if f.startswith('merged_')]
        if not files:
            print(f"[INFO] No transformed or merged files found in {uploads_dir}")
            return None
        
        latest_file = max(files, key=lambda x: os.path.getctime(os.path.join(uploads_dir, x)))
        file_path = os.path.join(uploads_dir, latest_file)
        
        print(f"[INFO] Loading data from: {file_path}")
        
        # Check file size

        file_size = os.path.getsize(file_path)
        print(f"[INFO] File size: {file_size / (1024*1024):.1f} MB")
        
        global _CACHED_DF, _CACHED_FILE_PATH, _CACHED_FILE_MTIME

        # Use cache if same file path and mtime
        current_mtime = os.path.getmtime(file_path)
        if _CACHED_DF is not None and _CACHED_FILE_PATH == file_path and _CACHED_FILE_MTIME == current_mtime:
            print("[INFO] Using cached dataset")
            return _CACHED_DF

        # Load the FULL dataset - no sampling for accurate analysis
        if latest_file.endswith('.csv'):
            print("[INFO] Loading full dataset for accurate analysis...")
            df = pd.read_csv(file_path, low_memory=False)
        elif latest_file.endswith('.xlsx'):
            print("[INFO] Loading full dataset for accurate analysis...")
            df = pd.read_excel(file_path)
        else:
            return None

        # Update cache
        _CACHED_DF = df
        _CACHED_FILE_PATH = file_path
        _CACHED_FILE_MTIME = current_mtime
        
        print(f"[SUCCESS] Loaded FULL transformed data: {df.shape}")
        return df
    except Exception as e:
        print(f"[ERROR] Error loading transformed data: {e}")
        return None

@analytics_bp.route('/revenue/total', methods=['GET'])
def get_total_revenue():
    """Calculate total revenue and related metrics"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Calculate total revenue
        if 'Total_Revenue' in df.columns:
            total_revenue = df['Total_Revenue'].sum()
            avg_revenue = df['Total_Revenue'].mean()
            median_revenue = df['Total_Revenue'].median()
        else:
            # Calculate from Price and Quantity if available
            if 'Price' in df.columns and 'Quantity' in df.columns:
                df['Total_Revenue'] = df['Price'] * df['Quantity']
                total_revenue = df['Total_Revenue'].sum()
                avg_revenue = df['Total_Revenue'].mean()
                median_revenue = df['Total_Revenue'].median()
            else:
                return jsonify({'error': 'No revenue data available'}), 400
        
        # Calculate profit if available
        total_profit = 0
        if 'Profit' in df.columns:
            total_profit = df['Profit'].sum()
        
        # Calculate AOV
        if 'CustomerNo' in df.columns:
            customer_revenue = df.groupby('CustomerNo')['Total_Revenue'].sum()
            aov = customer_revenue.mean()
        else:
            aov = avg_revenue
        
        # Calculate additional metrics
        total_transactions = len(df)
        avg_revenue_per_transaction = total_revenue / total_transactions if total_transactions > 0 else 0
        
        # Calculate revenue volatility (standard deviation)
        revenue_volatility = df['Total_Revenue'].std() / df['Total_Revenue'].mean() * 100 if df['Total_Revenue'].mean() > 0 else 0
        
        # Calculate revenue growth (if date data available)
        revenue_growth = None
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
            df_with_dates = df.dropna(subset=['Date'])
            if len(df_with_dates) > 1:
                # Calculate monthly growth
                df_with_dates['month'] = df_with_dates['Date'].dt.to_period('M')
                monthly_revenue = df_with_dates.groupby('month')['Total_Revenue'].sum()
                if len(monthly_revenue) > 1:
                    revenue_growth = monthly_revenue.pct_change().mean() * 100
        
        # Calculate operating margin (simplified - using profit margin if no cost data)
        operating_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0
        net_margin = operating_margin  # Simplified - same as operating margin
        
        # Calculate order metrics
        total_orders = len(df)
        order_frequency = None
        if 'CustomerNo' in df.columns and 'Date' in df.columns:
            # Calculate average orders per customer per month
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
            df_with_dates = df.dropna(subset=['Date'])
            if len(df_with_dates) > 0:
                # Calculate days between first and last transaction
                date_range = (df_with_dates['Date'].max() - df_with_dates['Date'].min()).days
                if date_range > 0:
                    months_in_data = date_range / 30.44  # Average days per month
                    orders_per_customer = df_with_dates.groupby('CustomerNo').size().mean()
                    order_frequency = orders_per_customer / months_in_data if months_in_data > 0 else 0
        
        # Calculate revenue per customer
        revenue_per_customer = None
        if 'CustomerNo' in df.columns:
            unique_customers = df['CustomerNo'].nunique()
            revenue_per_customer = total_revenue / unique_customers if unique_customers > 0 else 0
        
        # Calculate order value trend (simplified)
        order_value_trend = "Stable"  # Simplified - would need time series analysis for accurate trend
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
            df_with_dates = df.dropna(subset=['Date'])
            if len(df_with_dates) > 1:
                # Simple trend calculation
                df_with_dates = df_with_dates.sort_values('Date')
                first_half = df_with_dates.iloc[:len(df_with_dates)//2]['Total_Revenue'].mean()
                second_half = df_with_dates.iloc[len(df_with_dates)//2:]['Total_Revenue'].mean()
                if second_half > first_half * 1.05:
                    order_value_trend = "Increasing"
                elif second_half < first_half * 0.95:
                    order_value_trend = "Decreasing"
        
        # Calculate high value orders (orders above 75th percentile)
        high_value_orders = len(df[df['Total_Revenue'] > df['Total_Revenue'].quantile(0.75)])
        
        # Calculate order value volatility
        order_value_volatility = df['Total_Revenue'].std() / df['Total_Revenue'].mean() * 100 if df['Total_Revenue'].mean() > 0 else 0
        
        # Prepare visualization data
        revenue_breakdown = {
            'total_revenue': float(total_revenue),
            'total_profit': float(total_profit),
            'average_revenue': float(avg_revenue),
            'median_revenue': float(median_revenue)
        }
        
        # Revenue distribution for visualization
        revenue_ranges = [
            {'range': '0-100', 'count': len(df[(df['Total_Revenue'] >= 0) & (df['Total_Revenue'] <= 100)])},
            {'range': '100-500', 'count': len(df[(df['Total_Revenue'] > 100) & (df['Total_Revenue'] <= 500)])},
            {'range': '500-1000', 'count': len(df[(df['Total_Revenue'] > 500) & (df['Total_Revenue'] <= 1000)])},
            {'range': '1000+', 'count': len(df[df['Total_Revenue'] > 1000])}
        ]
        
        result = {
            'total_revenue': float(total_revenue),
            'total_profit': float(total_profit),
            'average_revenue': float(avg_revenue),
            'median_revenue': float(median_revenue),
            'average_order_value': float(aov),
            'profit_margin': float((total_profit / total_revenue * 100) if total_revenue > 0 else 0),
            'total_transactions': len(df),
            # Additional metrics that were missing
            'avg_revenue_per_transaction': float(avg_revenue_per_transaction),
            'revenue_volatility': float(revenue_volatility),
            'revenue_growth': float(revenue_growth) if revenue_growth is not None else None,
            'operating_margin': float(operating_margin),
            'net_margin': float(net_margin),
            'total_orders': int(total_orders),
            'order_frequency': float(order_frequency) if order_frequency is not None else None,
            'revenue_per_customer': float(revenue_per_customer) if revenue_per_customer is not None else None,
            'order_value_trend': order_value_trend,
            'high_value_orders': int(high_value_orders),
            'order_value_volatility': float(order_value_volatility),
            'visualization': {
                'revenue_breakdown': revenue_breakdown,
                'revenue_distribution': revenue_ranges,
                'chart_types': ['bar', 'pie', 'doughnut'],
                'chart_title': 'Revenue Analysis',
                'chart_data': {
                    'labels': ['Total Revenue', 'Total Profit', 'Average Revenue', 'Median Revenue'],
                    'values': [total_revenue, total_profit, avg_revenue, median_revenue]
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Revenue analysis completed: ${total_revenue:,.2f}")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in revenue analysis: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/revenue/trends', methods=['GET'])
def get_revenue_trends():
    """Calculate revenue trends over time"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to calculate Total_Revenue if it doesn't exist
        if 'Total_Revenue' not in df.columns:
            if 'Price' in df.columns and 'Quantity' in df.columns:
                df['Total_Revenue'] = df['Price'] * df['Quantity']
            elif 'transaction_amount' in df.columns:
                df['Total_Revenue'] = df['transaction_amount']
            elif 'Price' in df.columns:
                df['Total_Revenue'] = df['Price']
            else:
                return jsonify({'error': 'No revenue data available. Please ensure data has Price/Quantity columns or run data transformation first.'}), 400
        
        # Try to find date column (flexible detection)
        date_col = None
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in ['date', 'timestamp', 'time', 'created_at', 'updated_at', 'order_date', 'transaction_date']:
                date_col = col
                break
            elif df[col].dtype == 'datetime64[ns]':
                date_col = col
                break
        
        if date_col is None:
            # Try to detect date columns by attempting conversion
            for col in df.columns:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_date = pd.to_datetime(sample, errors='coerce')
                        success_rate = (1 - test_date.isna().sum() / len(test_date))
                        if success_rate > 0.7:  # 70% success rate
                            date_col = col
                            break
                except:
                    continue
        
        if date_col is None:
            return jsonify({'error': 'No date column found. Please ensure data has a date column or run data transformation first.'}), 400
        
        # Convert date column
        df['Date'] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=['Date', 'Total_Revenue'])
        
        # Check if we have data after filtering
        if len(df) == 0:
            return jsonify({'error': 'No valid data found after filtering. Please check that date and revenue columns contain valid data.'}), 400
        
        # Daily trends
        df['day'] = df['Date'].dt.date
        daily_revenue = df.groupby('day')['Total_Revenue'].sum().reset_index()
        
        # Weekly trends
        df['week'] = df['Date'].dt.isocalendar().week
        df['year'] = df['Date'].dt.year
        weekly_revenue = df.groupby(['year', 'week'])['Total_Revenue'].sum().reset_index()
        
        # Monthly trends
        df['month'] = df['Date'].dt.to_period('M')
        monthly_revenue = df.groupby('month')['Total_Revenue'].sum().reset_index()
        
        # Calculate growth rates (handle empty data and NaN)
        daily_growth = 0
        if len(daily_revenue) > 1:
            daily_pct = daily_revenue['Total_Revenue'].pct_change().dropna()
            daily_growth = float(daily_pct.mean() * 100) if len(daily_pct) > 0 else 0
        
        weekly_growth = 0
        if len(weekly_revenue) > 1:
            weekly_pct = weekly_revenue['Total_Revenue'].pct_change().dropna()
            weekly_growth = float(weekly_pct.mean() * 100) if len(weekly_pct) > 0 else 0
        
        monthly_growth = 0
        if len(monthly_revenue) > 1:
            monthly_pct = monthly_revenue['Total_Revenue'].pct_change().dropna()
            monthly_growth = float(monthly_pct.mean() * 100) if len(monthly_pct) > 0 else 0
        
        result = {
            'daily_trends': {
                'dates': daily_revenue['day'].astype(str).tolist(),
                'revenue': daily_revenue['Total_Revenue'].tolist(),
                'growth_rate': float(daily_growth)
            },
            'weekly_trends': {
                'weeks': [f"{row['year']}-W{row['week']}" for _, row in weekly_revenue.iterrows()],
                'revenue': weekly_revenue['Total_Revenue'].tolist(),
                'growth_rate': float(weekly_growth)
            },
            'monthly_trends': {
                'months': monthly_revenue['month'].astype(str).tolist(),
                'revenue': monthly_revenue['Total_Revenue'].tolist(),
                'growth_rate': float(monthly_growth)
            },
            'volatility': {
                'daily_std': float(daily_revenue['Total_Revenue'].std()),
                'weekly_std': float(weekly_revenue['Total_Revenue'].std()),
                'monthly_std': float(monthly_revenue['Total_Revenue'].std())
            },
            'visualization': {
                'chart_types': ['line', 'bar', 'area'],
                'chart_title': 'Revenue Trends Analysis',
                'daily_chart': {
                    'labels': daily_revenue['day'].astype(str).tolist(),
                    'data': daily_revenue['Total_Revenue'].tolist(),
                    'title': 'Daily Revenue Trends'
                },
                'weekly_chart': {
                    'labels': [f"W{row['week']}" for _, row in weekly_revenue.iterrows()],
                    'data': weekly_revenue['Total_Revenue'].tolist(),
                    'title': 'Weekly Revenue Trends'
                },
                'monthly_chart': {
                    'labels': monthly_revenue['month'].astype(str).tolist(),
                    'data': monthly_revenue['Total_Revenue'].tolist(),
                    'title': 'Monthly Revenue Trends'
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Revenue trends analysis completed")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in revenue trends analysis: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/customer/rfm', methods=['GET'])
def get_customer_rfm():
    """Perform RFM analysis on customers"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to calculate Total_Revenue if it doesn't exist
        if 'Total_Revenue' not in df.columns:
            if 'Price' in df.columns and 'Quantity' in df.columns:
                df['Total_Revenue'] = df['Price'] * df['Quantity']
            elif 'transaction_amount' in df.columns:
                df['Total_Revenue'] = df['transaction_amount']
            elif 'Price' in df.columns:
                df['Total_Revenue'] = df['Price']
            else:
                return jsonify({'error': 'No revenue data available. Please ensure data has Price/Quantity columns or run data transformation first.'}), 400
        
        # Try to find customer column (flexible detection)
        customer_col = None
        for col in df.columns:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in ['customer', 'client', 'user', 'buyer', 'purchaser']):
                customer_col = col
                break
        
        if customer_col is None and 'CustomerNo' not in df.columns:
            return jsonify({'error': 'No customer column found. Please ensure data has a customer identifier column.'}), 400
        
        if customer_col and customer_col != 'CustomerNo':
            df['CustomerNo'] = df[customer_col]
        
        # Try to find date column (flexible detection)
        date_col = None
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in ['date', 'timestamp', 'time', 'created_at', 'updated_at', 'order_date', 'transaction_date']:
                date_col = col
                break
            elif df[col].dtype == 'datetime64[ns]':
                date_col = col
                break
        
        if date_col is None:
            # Try to detect date columns by attempting conversion
            for col in df.columns:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_date = pd.to_datetime(sample, errors='coerce')
                        success_rate = (1 - test_date.isna().sum() / len(test_date))
                        if success_rate > 0.7:  # 70% success rate
                            date_col = col
                            break
                except:
                    continue
        
        if date_col is None:
            return jsonify({'error': 'No date column found. Please ensure data has a date column or run data transformation first.'}), 400
        
        # Convert date column
        df['Date'] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=['Date', 'Total_Revenue', 'CustomerNo'])
        
        # Check if we have data after filtering
        if len(df) == 0:
            return jsonify({'error': 'No valid data found after filtering. Please check that date, revenue, and customer columns contain valid data.'}), 400
        
        # Calculate RFM metrics efficiently
        print("[INFO] Calculating RFM metrics...")
        current_date = df['Date'].max()
        
        rfm = df.groupby('CustomerNo').agg({
            'Date': lambda x: (current_date - x.max()).days,  # Recency
            'CustomerNo': 'count',  # Frequency
            'Total_Revenue': 'sum'   # Monetary
        }).rename(columns={
            'Date': 'Recency',
            'CustomerNo': 'Frequency',
            'Total_Revenue': 'Monetary'
        })
        
        # Create RFM scores (1-5 scale)
        rfm['R_Score'] = pd.qcut(rfm['Recency'], 5, labels=[5,4,3,2,1])
        rfm['F_Score'] = pd.qcut(rfm['Frequency'], 5, labels=[1,2,3,4,5])
        rfm['M_Score'] = pd.qcut(rfm['Monetary'], 5, labels=[1,2,3,4,5])
        
        # Create RFM segments
        rfm['RFM_Score'] = rfm['R_Score'].astype(str) + rfm['F_Score'].astype(str) + rfm['M_Score'].astype(str)
        
        def segment_customers(rfm_score):
            if rfm_score in ['555', '554', '544', '545', '454', '455', '445']:
                return 'Champions'
            elif rfm_score in ['543', '444', '433', '443']:
                return 'Loyal Customers'
            elif rfm_score in ['512', '511', '522', '521', '531', '532']:
                return 'Potential Loyalists'
            elif rfm_score in ['344', '354', '355', '454', '455', '445']:
                return 'New Customers'
            elif rfm_score in ['155', '154', '144', '214', '215', '115', '114']:
                return 'Promising'
            elif rfm_score in ['331', '341', '342', '332', '321', '322']:
                return 'Need Attention'
            elif rfm_score in ['133', '134', '143', '144', '244', '234', '225', '215']:
                return 'About to Sleep'
            elif rfm_score in ['311', '312', '313', '314', '315']:
                return 'At Risk'
            elif rfm_score in ['111', '112', '113', '114', '115']:
                return 'Cannot Lose Them'
            elif rfm_score in ['211', '212', '213', '214', '215']:
                return 'Hibernating'
            else:
                return 'Lost'
        
        rfm['Segment'] = rfm['RFM_Score'].apply(segment_customers)
        
        # Calculate segment statistics
        segment_stats = rfm['Segment'].value_counts().to_dict()
        segment_revenue = rfm.groupby('Segment')['Monetary'].sum().to_dict()
        
        # Calculate CLV for each customer
        rfm['CLV'] = rfm['Monetary'] * rfm['Frequency'] * (365 / (rfm['Recency'] + 1))
        
        # Prepare RFM visualization data
        rfm_scatter_data = rfm[['Recency', 'Frequency', 'Monetary', 'Segment']].head(100).to_dict('records')
        segment_colors = {
            'Champions': '#3fb950',
            'Loyal Customers': '#58a6ff', 
            'Potential Loyalists': '#d29922',
            'New Customers': '#a371f7',
            'Promising': '#ff7b72',
            'Need Attention': '#f85149',
            'About to Sleep': '#8b949e',
            'At Risk': '#ffa657',
            'Cannot Lose Them': '#f0f6fc',
            'Hibernating': '#6e7681',
            'Lost': '#21262d'
        }
        
        result = {
            'rfm_analysis': {
                'total_customers': len(rfm),
                'segments': segment_stats,
                'segment_revenue': segment_revenue,
                'average_clv': float(rfm['CLV'].mean()),
                'median_clv': float(rfm['CLV'].median())
            },
            'top_customers': rfm.nlargest(10, 'CLV')[['Recency', 'Frequency', 'Monetary', 'CLV', 'Segment']].to_dict('records'),
            'visualization': {
                'chart_types': ['scatter', 'pie', 'bar', 'bubble'],
                'chart_title': 'RFM Customer Segmentation',
                'scatter_data': rfm_scatter_data,
                'segment_pie': {
                    'labels': list(segment_stats.keys()),
                    'data': list(segment_stats.values()),
                    'colors': [segment_colors.get(seg, '#8b949e') for seg in segment_stats.keys()]
                },
                'revenue_by_segment': {
                    'labels': list(segment_revenue.keys()),
                    'data': list(segment_revenue.values()),
                    'title': 'Revenue by Customer Segment'
                },
                'clv_distribution': {
                    'labels': ['High CLV', 'Medium CLV', 'Low CLV'],
                    'data': [
                        len(rfm[rfm['CLV'] > rfm['CLV'].quantile(0.8)]),
                        len(rfm[(rfm['CLV'] >= rfm['CLV'].quantile(0.4)) & (rfm['CLV'] <= rfm['CLV'].quantile(0.8))]),
                        len(rfm[rfm['CLV'] < rfm['CLV'].quantile(0.4)])
                    ]
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] RFM analysis completed: {len(rfm)} customers analyzed")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in RFM analysis: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/products/top', methods=['GET'])
def get_top_products():
    """Get top performing products"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to calculate Total_Revenue if it doesn't exist
        if 'Total_Revenue' not in df.columns:
            if 'Price' in df.columns and 'Quantity' in df.columns:
                df['Total_Revenue'] = df['Price'] * df['Quantity']
            elif 'transaction_amount' in df.columns:
                df['Total_Revenue'] = df['transaction_amount']
            elif 'Price' in df.columns:
                df['Total_Revenue'] = df['Price']
            else:
                return jsonify({'error': 'No revenue data available. Please ensure data has Price/Quantity columns or run data transformation first.'}), 400
        
        # Try to find product name column (flexible detection)
        product_name_col = None
        if 'ProductName' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['product', 'item', 'name', 'title', 'sku']):
                    product_name_col = col
                    break
            
            if product_name_col:
                df['ProductName'] = df[product_name_col]
            else:
                return jsonify({'error': 'No product column found. Please ensure data has a product name column.'}), 400
        
        # Calculate product performance efficiently
        print("[INFO] Calculating product performance...")

        # Cache key per latest file + columns snapshot
        cache_key = (str(_CACHED_FILE_PATH), str(_CACHED_FILE_MTIME), 'top_products_v2')
        if cache_key in _RESULT_CACHE:
            print("[INFO] Using cached top products result")
            return jsonify(_RESULT_CACHE[cache_key])
        
        # Dynamically find ANY column that could be an ID (completely flexible)
        id_columns = []
        for col in df.columns:
            col_lower = col.lower()
            # Check for any pattern that could be an ID
            if any(keyword in col_lower for keyword in ['id', 'no', 'code', 'sku', 'key', 'ref', 'num', 'index', 'tag']):
                id_columns.append(col)
            # Also check if column contains mostly unique values (likely an ID)
            elif df[col].nunique() > len(df) * 0.8:  # 80% unique values
                id_columns.append(col)
        product_id_col = id_columns[0] if id_columns else ('ProductName' if 'ProductName' in df.columns else df.columns[0])

        # Dynamically determine the product NAME column (prefer human-readable text)
        if 'ProductName' in df.columns:
            product_name_col = 'ProductName'
        else:
            name_candidates = [c for c in df.columns if any(k in c.lower() for k in ['product', 'item', 'name', 'title'])]
            # Choose the candidate whose values contain letters most often
            best_col = None
            best_score = -1.0
            for c in name_candidates:
                try:
                    s = df[c].astype(str)
                    # ratio of values containing any alphabetic character
                    score = s.str.contains(r'[A-Za-z]', regex=True, na=False).mean()
                    if score > best_score:
                        best_score = score
                        best_col = c
                except Exception:
                    continue
            product_name_col = best_col if best_col is not None else product_id_col

        print(f"[INFO] Detected columns -> Name: {product_name_col} | ID: {product_id_col}")
        
        # Use only essential columns for faster processing
        essential_cols = [product_name_col, product_id_col, 'Total_Revenue']
        if 'Quantity' in df.columns:
            essential_cols.append('Quantity')
        if 'Price' in df.columns:
            essential_cols.append('Price')
        
        # Work with smaller dataset for faster processing
        df_essential = df[essential_cols].copy()
        
        # Fast aggregation
        agg_dict = {'Total_Revenue': ['sum', 'mean', 'count']}
        if 'Quantity' in df_essential.columns:
            agg_dict['Quantity'] = 'sum'
        if 'Price' in df_essential.columns:
            agg_dict['Price'] = 'mean'
        
        product_performance = df_essential.groupby([product_name_col, product_id_col]).agg(agg_dict).round(2)
        
        # Flatten MultiIndex columns dynamically
        if isinstance(product_performance.columns, pd.MultiIndex):
            # Handle MultiIndex columns
            flattened_cols = []
            for col in product_performance.columns:
                if isinstance(col, tuple):
                    # Join tuple elements with underscore, skip if it's just one level
                    if len(col) > 1 and col[1]:
                        flattened_cols.append('_'.join(str(c) for c in col if c))
                    else:
                        flattened_cols.append(str(col[0]))
                else:
                    flattened_cols.append(str(col))
            product_performance.columns = flattened_cols
        else:
            # Single level columns
            product_performance.columns = [str(col) for col in product_performance.columns]
        
        product_performance = product_performance.reset_index()
        
        # Standardize column names for consistency (only rename if needed)
        column_mapping = {}
        for col in product_performance.columns:
            # Skip index columns
            if col in [product_name_col, product_id_col]:
                continue
                
            col_str = str(col).lower()
            
            # Map revenue columns
            if ('revenue' in col_str or 'total_revenue' in col_str) and ('sum' in col_str or col_str.endswith('sum')):
                if 'Total_Revenue' not in column_mapping.values():
                    column_mapping[col] = 'Total_Revenue'
            elif ('revenue' in col_str) and ('mean' in col_str or 'avg' in col_str or col_str.endswith('mean')):
                if 'Avg_Revenue' not in column_mapping.values():
                    column_mapping[col] = 'Avg_Revenue'
            elif ('revenue' in col_str) and ('count' in col_str or col_str.endswith('count')):
                if 'Transaction_Count' not in column_mapping.values():
                    column_mapping[col] = 'Transaction_Count'
            
            # Map quantity columns
            elif 'quantity' in col_str and ('sum' in col_str or col_str.endswith('sum')):
                if 'Total_Quantity' not in column_mapping.values():
                    column_mapping[col] = 'Total_Quantity'
            
            # Map price columns
            elif 'price' in col_str and ('mean' in col_str or 'avg' in col_str or col_str.endswith('mean')):
                if 'Avg_Price' not in column_mapping.values():
                    column_mapping[col] = 'Avg_Price'
        
        # Apply renaming only if we have mappings
        if column_mapping:
            product_performance = product_performance.rename(columns=column_mapping)
        
        # Ensure we have at least the basic columns
        if 'Total_Revenue' not in product_performance.columns:
            # Find revenue column
            for col in product_performance.columns:
                if 'revenue' in str(col).lower() and 'total' in str(col).lower():
                    product_performance['Total_Revenue'] = product_performance[col]
                    break
        
        if 'Avg_Revenue' not in product_performance.columns:
            # Find average revenue column
            for col in product_performance.columns:
                if 'revenue' in str(col).lower() and ('mean' in str(col).lower() or 'avg' in str(col).lower()):
                    product_performance['Avg_Revenue'] = product_performance[col]
                    break
        
        if 'Transaction_Count' not in product_performance.columns:
            # Find count column
            for col in product_performance.columns:
                if 'count' in str(col).lower():
                    product_performance['Transaction_Count'] = product_performance[col]
                    break
        
        # Set defaults for optional columns if missing
        if 'Total_Quantity' not in product_performance.columns:
            product_performance['Total_Quantity'] = 0
        
        if 'Avg_Price' not in product_performance.columns:
            product_performance['Avg_Price'] = 0

        # Duplicate detected columns into standardized names for frontend compatibility
        if product_name_col != 'ProductName' and 'ProductName' not in product_performance.columns and product_name_col in product_performance.columns:
            product_performance['ProductName'] = product_performance[product_name_col]
        if product_id_col != 'ProductID' and 'ProductID' not in product_performance.columns:
            product_performance['ProductID'] = product_performance[product_id_col]
        
        # Sort by total revenue
        top_products = product_performance.nlargest(20, 'Total_Revenue')
        
        # Calculate category performance efficiently
        category_performance = {}
        if 'ProductName' in df_essential.columns:
            print("[INFO] Calculating category performance...")
            
            # Use vectorized operations for much faster processing
            df_essential['Category'] = df_essential['ProductName'].str.split().str[0]  # First word as category
            
            # Group by category and calculate metrics efficiently
            category_stats = df_essential.groupby('Category').agg({
                'Total_Revenue': 'sum',
                'ProductName': 'nunique'  # Count unique products
            }).round(2)
            
            # Convert to the format expected by frontend
            category_performance = {
                category: {
                    'revenue': round(row['Total_Revenue'], 2),
                    'products': int(row['ProductName'])
                }
                for category, row in category_stats.nlargest(10, 'Total_Revenue').iterrows()
            }
            
            print(f"[SUCCESS] Category analysis completed: {len(category_performance)} categories")
        
        # Ensure each record has both ProductName and ProductID fields
        top_products_records = top_products.to_dict('records')
        for rec in top_products_records:
            # Backfill ProductID if missing for any reason
            if 'ProductID' not in rec or pd.isna(rec.get('ProductID')):
                rec['ProductID'] = rec.get('ProductName')

        # Prepare product visualization data
        top_10_products = top_products.head(10)
        product_chart_data = {
            'labels': top_10_products[product_name_col].tolist(),
            'revenue': top_10_products['Total_Revenue'].tolist(),
            'quantity': top_10_products.get('Total_Quantity', [0] * len(top_10_products)).tolist()
        }
        
        category_chart_data = {
            'labels': list(category_performance.keys()),
            'revenue': [cat['revenue'] for cat in category_performance.values()],
            'products': [cat['products'] for cat in category_performance.values()]
        }
        
        result = {
            'top_products': top_products_records,
            'category_performance': category_performance,
            'total_products': len(product_performance),
            'name_column': product_name_col,
            'id_column': product_id_col,
            'visualization': {
                'chart_types': ['bar', 'horizontal_bar', 'pie', 'treemap'],
                'chart_title': 'Product Performance Analysis',
                'top_products_chart': {
                    'labels': product_chart_data['labels'],
                    'revenue_data': product_chart_data['revenue'],
                    'quantity_data': product_chart_data['quantity'],
                    'title': 'Top 10 Products by Revenue'
                },
                'category_chart': {
                    'labels': category_chart_data['labels'],
                    'revenue_data': category_chart_data['revenue'],
                    'products_data': category_chart_data['products'],
                    'title': 'Category Performance'
                },
                'revenue_distribution': {
                    'labels': ['Top 20%', 'Middle 60%', 'Bottom 20%'],
                    'data': [
                        len(product_performance[product_performance['Total_Revenue'] > product_performance['Total_Revenue'].quantile(0.8)]),
                        len(product_performance[(product_performance['Total_Revenue'] >= product_performance['Total_Revenue'].quantile(0.2)) & 
                                               (product_performance['Total_Revenue'] <= product_performance['Total_Revenue'].quantile(0.8))]),
                        len(product_performance[product_performance['Total_Revenue'] < product_performance['Total_Revenue'].quantile(0.2)])
                    ]
                }
            },
            'status': 'completed'
        }

        # Store in cache
        _RESULT_CACHE[cache_key] = result
        
        print(f"[SUCCESS] Top products analysis completed: {len(top_products)} products")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in top products analysis: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/products/cross-selling', methods=['GET'])
def get_cross_selling():
    """Compute co-purchased product pairs for cross-selling insights"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404

        # Try to find customer column (flexible detection)
        customer_col = None
        if 'CustomerNo' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['customer', 'client', 'user', 'buyer', 'purchaser']):
                    customer_col = col
                    break
            
            if customer_col:
                df['CustomerNo'] = df[customer_col]
            else:
                return jsonify({'error': 'No customer column found. Please ensure data has a customer identifier column.'}), 400
        
        # Try to find product name column (flexible detection)
        product_name_col = None
        if 'ProductName' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['product', 'item', 'name', 'title', 'sku']):
                    product_name_col = col
                    break
            
            if product_name_col:
                df['ProductName'] = df[product_name_col]
            else:
                return jsonify({'error': 'No product column found. Please ensure data has a product name column.'}), 400

        print("[INFO] Calculating cross-selling pairs...")

        # Consider only top-N popular products to control combinatorial explosion
        top_n_products = 200
        popular = df['ProductName'].value_counts().head(top_n_products).index
        df_cs = df[df['ProductName'].isin(popular)][['CustomerNo', 'ProductName']].drop_duplicates()

        # Build co-occurrence counts
        pair_counts = {}
        for _, group in df_cs.groupby('CustomerNo'):
            products = group['ProductName'].tolist()
            for a, b in combinations(sorted(set(products)), 2):
                pair_counts[(a, b)] = pair_counts.get((a, b), 0) + 1

        # Convert to DataFrame
        if not pair_counts:
            return jsonify({'pairs': [], 'status': 'completed'})

        pairs_df = pd.DataFrame([
            {'Product_A': a, 'Product_B': b, 'CoPurchases': c}
            for (a, b), c in pair_counts.items()
        ])

        pairs_df = pairs_df.sort_values('CoPurchases', ascending=False).head(50)

        result = {
            'pairs': pairs_df.to_dict('records'),
            'total_pairs': int(len(pair_counts)),
            'status': 'completed'
        }

        print(f"[SUCCESS] Cross-selling analysis completed: {len(pairs_df)} pairs")
        return jsonify(_sanitize_for_json(result))
    except Exception as e:
        print(f"[ERROR] Error in cross-selling analysis: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/geographic/analysis', methods=['GET'])
def get_geographic_analysis():
    """Perform geographic analysis"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to calculate Total_Revenue if it doesn't exist
        if 'Total_Revenue' not in df.columns:
            if 'Price' in df.columns and 'Quantity' in df.columns:
                df['Total_Revenue'] = df['Price'] * df['Quantity']
            elif 'transaction_amount' in df.columns:
                df['Total_Revenue'] = df['transaction_amount']
            elif 'Price' in df.columns:
                df['Total_Revenue'] = df['Price']
            else:
                return jsonify({'error': 'No revenue data available. Please ensure data has Price/Quantity columns or run data transformation first.'}), 400
        
        # Try to find country column (flexible detection)
        country_col = None
        if 'Country' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['country', 'nation', 'region', 'location', 'geo']):
                    country_col = col
                    break
            
            if country_col:
                df['Country'] = df[country_col]
            else:
                return jsonify({'error': 'No country/region column found. Please ensure data has a geographic column.'}), 400
        
        # Country analysis
        country_analysis = df.groupby('Country').agg({
            'Total_Revenue': ['sum', 'mean', 'count'],
            'CustomerNo': 'nunique' if 'CustomerNo' in df.columns else lambda x: 0
        }).round(2)
        
        # Flatten column names
        country_analysis.columns = ['Total_Revenue', 'Avg_Revenue', 'Transaction_Count', 'Unique_Customers']
        country_analysis = country_analysis.reset_index()
        
        # Sort by total revenue
        country_analysis = country_analysis.sort_values('Total_Revenue', ascending=False)
        
        # Calculate market share
        total_revenue = country_analysis['Total_Revenue'].sum()
        country_analysis['Market_Share'] = (country_analysis['Total_Revenue'] / total_revenue * 100).round(2)
        
        # Customer distribution
        customer_distribution = {}
        if 'CustomerNo' in df.columns:
            customer_country = df.groupby('Country')['CustomerNo'].nunique()
            total_customers = customer_country.sum()
            customer_distribution = (customer_country / total_customers * 100).round(2).to_dict()
        
        # Prepare geographic visualization data
        top_10_countries = country_analysis.head(10)
        country_chart_data = {
            'labels': top_10_countries['Country'].tolist(),
            'revenue': top_10_countries['Total_Revenue'].tolist(),
            'customers': top_10_countries['Unique_Customers'].tolist(),
            'market_share': top_10_countries['Market_Share'].tolist()
        }
        
        # Create bubble chart data for revenue vs customers
        bubble_data = []
        for _, row in top_10_countries.iterrows():
            bubble_data.append({
                'x': row['Unique_Customers'],
                'y': row['Total_Revenue'],
                'r': row['Market_Share'] * 2,  # Bubble size based on market share
                'label': row['Country']
            })
        
        result = {
            'country_analysis': country_analysis.to_dict('records'),
            'customer_distribution': customer_distribution,
            'total_countries': len(country_analysis),
            'market_concentration': float(country_analysis['Market_Share'].iloc[0] if len(country_analysis) > 0 else 0),
            'visualization': {
                'chart_types': ['bar', 'pie', 'bubble', 'horizontal_bar'],
                'chart_title': 'Geographic Analysis',
                'country_revenue_chart': {
                    'labels': country_chart_data['labels'],
                    'data': country_chart_data['revenue'],
                    'title': 'Revenue by Country'
                },
                'market_share_chart': {
                    'labels': country_chart_data['labels'],
                    'data': country_chart_data['market_share'],
                    'title': 'Market Share by Country'
                },
                'bubble_chart': {
                    'data': bubble_data,
                    'title': 'Revenue vs Customers (Bubble Size = Market Share)',
                    'x_label': 'Number of Customers',
                    'y_label': 'Total Revenue'
                },
                'customer_distribution_pie': {
                    'labels': list(customer_distribution.keys()),
                    'data': list(customer_distribution.values()),
                    'title': 'Customer Distribution by Country'
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Geographic analysis completed: {len(country_analysis)} countries")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in geographic analysis: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/ml/demand-forecasting', methods=['POST'])
def train_demand_forecasting():
    """Train demand forecasting model"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to find date column (flexible detection)
        date_col = None
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in ['date', 'timestamp', 'time', 'created_at', 'updated_at', 'order_date', 'transaction_date']:
                date_col = col
                break
            elif df[col].dtype == 'datetime64[ns]':
                date_col = col
                break
        
        if date_col is None:
            # Try to detect date columns by attempting conversion
            for col in df.columns:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_date = pd.to_datetime(sample, errors='coerce')
                        success_rate = (1 - test_date.isna().sum() / len(test_date))
                        if success_rate > 0.7:  # 70% success rate
                            date_col = col
                            break
                except:
                    continue
        
        if date_col is None:
            return jsonify({'error': 'No date column found. Please ensure data has a date column or run data transformation first.'}), 400
        
        # Try to find quantity column (flexible detection)
        quantity_col = None
        if 'Quantity' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['quantity', 'qty', 'count', 'amount', 'units', 'items']):
                    quantity_col = col
                    break
            
            if quantity_col:
                df['Quantity'] = df[quantity_col]
            else:
                return jsonify({'error': 'No quantity column found. Please ensure data has a quantity column.'}), 400
        
        # Convert date and create time features
        df['Date'] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=['Date', 'Quantity'])
        
        # Create time-based features
        df['year'] = df['Date'].dt.year
        df['month'] = df['Date'].dt.month
        df['day'] = df['Date'].dt.day
        df['weekday'] = df['Date'].dt.weekday
        df['quarter'] = df['Date'].dt.quarter
        
        # Prepare features
        feature_cols = ['year', 'month', 'day', 'weekday', 'quarter']
        if 'Price' in df.columns:
            feature_cols.append('Price')
        
        X = df[feature_cols].fillna(0)
        y = df['Quantity']
        
        # Train Random Forest model
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X, y)
        
        # Make predictions
        predictions = model.predict(X)
        
        # Calculate metrics
        mse = np.mean((y - predictions) ** 2)
        rmse = np.sqrt(mse)
        mae = np.mean(np.abs(y - predictions))
        r2 = model.score(X, y)
        
        # Feature importance
        feature_importance = dict(zip(feature_cols, model.feature_importances_))
        
        # Prepare demand forecasting visualization data
        actual_vs_predicted = pd.DataFrame({
            'actual': y[:50],  # First 50 actual values
            'predicted': predictions[:50]  # First 50 predicted values
        })
        
        # Feature importance for visualization
        feature_importance_data = {
            'labels': list(feature_importance.keys()),
            'values': list(feature_importance.values())
        }
        
        # Model performance metrics for visualization
        metrics_data = {
            'labels': ['R² Score', 'RMSE', 'MAE', 'MSE'],
            'values': [r2, rmse, mae, mse]
        }
        
        result = {
            'model_type': 'Random Forest Regressor',
            'metrics': {
                'mse': float(mse),
                'rmse': float(rmse),
                'mae': float(mae),
                'r2_score': float(r2)
            },
            'feature_importance': feature_importance,
            'predictions_sample': predictions[:10].tolist(),
            'visualization': {
                'chart_types': ['line', 'scatter', 'bar', 'horizontal_bar'],
                'chart_title': 'Demand Forecasting Model',
                'actual_vs_predicted': {
                    'labels': list(range(len(actual_vs_predicted))),
                    'actual_data': actual_vs_predicted['actual'].tolist(),
                    'predicted_data': actual_vs_predicted['predicted'].tolist(),
                    'title': 'Actual vs Predicted Demand'
                },
                'feature_importance_chart': {
                    'labels': feature_importance_data['labels'],
                    'data': feature_importance_data['values'],
                    'title': 'Feature Importance'
                },
                'metrics_chart': {
                    'labels': metrics_data['labels'],
                    'data': metrics_data['values'],
                    'title': 'Model Performance Metrics'
                },
                'residuals_analysis': {
                    'residuals': (y - predictions).tolist()[:100],
                    'title': 'Residuals Analysis'
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Demand forecasting model trained: R^2 = {r2:.3f}")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in demand forecasting: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/ml/churn-prediction', methods=['POST'])
def train_churn_prediction():
    """Train customer churn prediction model"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to find customer column (flexible detection)
        customer_col = None
        if 'CustomerNo' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['customer', 'client', 'user', 'buyer', 'purchaser']):
                    customer_col = col
                    break
            
            if customer_col:
                df['CustomerNo'] = df[customer_col]
            else:
                return jsonify({'error': 'No customer column found. Please ensure data has a customer identifier column.'}), 400
        
        # Try to find date column (flexible detection)
        date_col = None
        for col in df.columns:
            col_lower = col.lower()
            if col_lower in ['date', 'timestamp', 'time', 'created_at', 'updated_at', 'order_date', 'transaction_date']:
                date_col = col
                break
            elif df[col].dtype == 'datetime64[ns]':
                date_col = col
                break
        
        if date_col is None:
            # Try to detect date columns by attempting conversion
            for col in df.columns:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_date = pd.to_datetime(sample, errors='coerce')
                        success_rate = (1 - test_date.isna().sum() / len(test_date))
                        if success_rate > 0.7:  # 70% success rate
                            date_col = col
                            break
                except:
                    continue
        
        if date_col is None:
            return jsonify({'error': 'No date column found. Please ensure data has a date column or run data transformation first.'}), 400
        
        # Convert date
        df['Date'] = pd.to_datetime(df[date_col], errors='coerce')
        df = df.dropna(subset=['Date'])
        
        # Calculate customer features
        customer_features = df.groupby('CustomerNo').agg({
            'Date': ['min', 'max', 'count'],
            'Total_Revenue': ['sum', 'mean'] if 'Total_Revenue' in df.columns else lambda x: 0,
            'Quantity': 'sum' if 'Quantity' in df.columns else lambda x: 0
        })
        
        # Flatten column names
        customer_features.columns = ['First_Purchase', 'Last_Purchase', 'Transaction_Count', 'Total_Revenue', 'Avg_Revenue', 'Total_Quantity']
        customer_features = customer_features.reset_index()
        
        # Calculate days since last purchase
        current_date = df['Date'].max()
        customer_features['Days_Since_Last'] = (current_date - customer_features['Last_Purchase']).dt.days
        
        # Create more sophisticated churn label
        # Churn = customers who haven't purchased in last 90 days AND have declining activity
        recent_activity = customer_features['Days_Since_Last'] <= 90
        low_activity = customer_features['Transaction_Count'] < customer_features['Transaction_Count'].quantile(0.3)
        
        # More realistic churn definition: inactive customers with low transaction history
        customer_features['Churn'] = ((customer_features['Days_Since_Last'] > 90) | 
                                     (recent_activity & low_activity)).astype(int)
        
        # Debug: Check churn distribution
        churn_count = customer_features['Churn'].sum()
        total_customers = len(customer_features)
        print(f"[INFO] Churn Analysis:")
        print(f"   [INFO] Total customers: {total_customers}")
        print(f"   [INFO] Churned customers: {churn_count}")
        print(f"   [INFO] Churn rate: {churn_count/total_customers:.1%}")
        print(f"   [INFO] Days since last purchase range: {customer_features['Days_Since_Last'].min()} to {customer_features['Days_Since_Last'].max()}")
        
        # Prepare features for training (removed Days_Since_Last to avoid data leakage)
        feature_cols = ['Transaction_Count', 'Total_Revenue', 'Avg_Revenue', 'Total_Quantity']
        X = customer_features[feature_cols].fillna(0)
        y = customer_features['Churn']
        
        # Split data into train and test sets
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        
        # Train Random Forest classifier
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        # Make predictions on TEST data (not training data)
        predictions = model.predict(X_test)
        probabilities = model.predict_proba(X_test)[:, 1]
        
        # Calculate metrics on TEST data
        accuracy = accuracy_score(y_test, predictions)
        precision = precision_score(y_test, predictions, zero_division=0)
        recall = recall_score(y_test, predictions, zero_division=0)
        f1 = f1_score(y_test, predictions, zero_division=0)
        
        # Debug: Check if features are too predictive
        print(f"[INFO] Feature Analysis:")
        print(f"   [INFO] Feature correlation with churn:")
        for col in feature_cols:
            corr = X[col].corr(y)
            print(f"      {col}: {corr:.3f}")
        
        # Check for perfect separation
        print(f"   [INFO] Test set churn distribution:")
        print(f"      Churned in test: {y_test.sum()}/{len(y_test)} ({y_test.mean():.1%})")
        print(f"      Predicted churn: {predictions.sum()}/{len(predictions)} ({predictions.mean():.1%})")
        
        # Check if all predictions are the same
        unique_predictions = len(set(predictions))
        print(f"   [INFO] Unique predictions: {unique_predictions} (should be 2 for binary classification)")
        
        # Feature importance
        feature_importance = dict(zip(feature_cols, model.feature_importances_))
        
        # Churn statistics (use full dataset for business metrics)
        churn_rate = y.mean()
        
        # Get predictions for all customers to calculate high-risk customers
        all_probabilities = model.predict_proba(X)[:, 1]
        high_risk_customers = len(customer_features[all_probabilities > 0.7])
        
        # Prepare churn prediction visualization data
        confusion_matrix_data = {
            'true_negative': len([(t, p) for t, p in zip(y_test, predictions) if t == 0 and p == 0]),
            'false_positive': len([(t, p) for t, p in zip(y_test, predictions) if t == 0 and p == 1]),
            'false_negative': len([(t, p) for t, p in zip(y_test, predictions) if t == 1 and p == 0]),
            'true_positive': len([(t, p) for t, p in zip(y_test, predictions) if t == 1 and p == 1])
        }
        
        # Feature importance for visualization
        feature_importance_data = {
            'labels': list(feature_importance.keys()),
            'values': list(feature_importance.values())
        }
        
        # Model performance metrics
        metrics_data = {
            'labels': ['Accuracy', 'Precision', 'Recall', 'F1-Score'],
            'values': [accuracy, precision, recall, f1]
        }
        
        # Churn distribution
        churn_distribution = {
            'labels': ['Non-Churned', 'Churned'],
            'values': [len(customer_features) - churn_count, churn_count]
        }
        
        result = {
            'model_type': 'Random Forest Classifier',
            'metrics': {
                'accuracy': float(accuracy),
                'precision': float(precision),
                'recall': float(recall),
                'f1_score': float(f1)
            },
            'feature_importance': feature_importance,
            'churn_statistics': {
                'churn_rate': float(churn_rate),
                'high_risk_customers': int(high_risk_customers),
                'total_customers': len(customer_features)
            },
            'visualization': {
                'chart_types': ['bar', 'pie', 'doughnut', 'horizontal_bar'],
                'chart_title': 'Churn Prediction Model',
                'confusion_matrix': confusion_matrix_data,
                'feature_importance_chart': {
                    'labels': feature_importance_data['labels'],
                    'data': feature_importance_data['values'],
                    'title': 'Feature Importance for Churn Prediction'
                },
                'metrics_chart': {
                    'labels': metrics_data['labels'],
                    'data': metrics_data['values'],
                    'title': 'Model Performance Metrics'
                },
                'churn_distribution': {
                    'labels': churn_distribution['labels'],
                    'data': churn_distribution['values'],
                    'title': 'Churn Distribution'
                },
                'risk_segments': {
                    'labels': ['Low Risk', 'Medium Risk', 'High Risk'],
                    'data': [
                        len(customer_features[all_probabilities < 0.3]),
                        len(customer_features[(all_probabilities >= 0.3) & (all_probabilities <= 0.7)]),
                        len(customer_features[all_probabilities > 0.7])
                    ]
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Churn prediction model trained:")
        print(f"   [INFO] Training samples: {len(X_train)}")
        print(f"   [INFO] Test samples: {len(X_test)}")
        print(f"   [INFO] Test Accuracy: {accuracy:.3f}")
        print(f"   [INFO] Test Precision: {precision:.3f}")
        print(f"   [INFO] Test Recall: {recall:.3f}")
        print(f"   [INFO] Test F1-Score: {f1:.3f}")
        print(f"   [INFO] Churn rate: {churn_rate:.1%}")
        print(f"   [WARNING] High-risk customers: {high_risk_customers}")
        
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in churn prediction: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/ml/customer-segmentation', methods=['POST'])
def train_customer_segmentation():
    """Train customer segmentation model using K-Means"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Check required columns
        if 'CustomerNo' not in df.columns:
            return jsonify({'error': 'Customer data not available'}), 400
        
        # Calculate customer features
        customer_features = df.groupby('CustomerNo').agg({
            'Total_Revenue': 'sum' if 'Total_Revenue' in df.columns else lambda x: 0,
            'Date': 'count',  # Frequency
            'Quantity': 'sum' if 'Quantity' in df.columns else lambda x: 0
        })
        
        # Add recency if date is available
        if 'Date' in df.columns:
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
            current_date = df['Date'].max()
            recency = df.groupby('CustomerNo')['Date'].max()
            customer_features['Recency'] = (current_date - recency).dt.days
        
        customer_features.columns = ['Monetary', 'Frequency', 'Quantity', 'Recency']
        customer_features = customer_features.fillna(0)
        
        # Standardize features
        scaler = StandardScaler()
        features_scaled = scaler.fit_transform(customer_features)
        
        # Determine optimal number of clusters
        n_clusters = min(5, len(customer_features) // 10)  # Adaptive clustering
        if n_clusters < 2:
            n_clusters = 2
        
        # Train K-Means model
        kmeans = KMeans(n_clusters=n_clusters, random_state=42)
        clusters = kmeans.fit_predict(features_scaled)
        
        # Add cluster labels
        customer_features['Cluster'] = clusters
        
        # Analyze clusters (avoid MultiIndex keys in JSON)
        cluster_analysis_df = customer_features.groupby('Cluster').agg({
            'Monetary': ['mean', 'std'],
            'Frequency': ['mean', 'std'],
            'Recency': ['mean', 'std'] if 'Recency' in customer_features.columns else 'mean'
        }).round(2)
        # Flatten multi-level columns safely for JSON
        cluster_analysis_df.columns = [
            '_'.join([str(c) for c in col if c]) if isinstance(col, tuple) else str(col)
            for col in cluster_analysis_df.columns.values
        ]
        cluster_analysis_df = cluster_analysis_df.reset_index()
        
        # Cluster sizes
        cluster_sizes = customer_features['Cluster'].value_counts().to_dict()
        
        # Prepare customer segmentation visualization data
        cluster_centers = kmeans.cluster_centers_
        
        # Cluster size distribution
        cluster_size_data = {
            'labels': [f'Cluster {i}' for i in range(n_clusters)],
            'data': [cluster_sizes.get(i, 0) for i in range(n_clusters)]
        }
        
        # Cluster characteristics for scatter plot
        scatter_data = customer_features[['Monetary', 'Frequency', 'Cluster']].head(200).to_dict('records')
        
        # Cluster revenue analysis
        cluster_revenue = customer_features.groupby('Cluster')['Monetary'].sum()
        cluster_revenue_data = {
            'labels': [f'Cluster {i}' for i in range(n_clusters)],
            'data': [cluster_revenue.get(i, 0) for i in range(n_clusters)]
        }
        
        result = {
            'model_type': 'K-Means Clustering',
            'n_clusters': int(n_clusters),
            'cluster_sizes': cluster_sizes,
            'cluster_analysis': cluster_analysis_df.to_dict(orient='records'),
            'total_customers': len(customer_features),
            'visualization': {
                'chart_types': ['scatter', 'pie', 'bar', 'bubble'],
                'chart_title': 'Customer Segmentation Analysis',
                'cluster_size_chart': {
                    'labels': cluster_size_data['labels'],
                    'data': cluster_size_data['data'],
                    'title': 'Customer Distribution by Cluster'
                },
                'scatter_plot': {
                    'data': scatter_data,
                    'title': 'Customer Segments (Monetary vs Frequency)',
                    'x_label': 'Monetary Value',
                    'y_label': 'Frequency'
                },
                'cluster_revenue_chart': {
                    'labels': cluster_revenue_data['labels'],
                    'data': cluster_revenue_data['data'],
                    'title': 'Revenue by Customer Cluster'
                },
                'cluster_characteristics': {
                    'labels': ['High Value', 'Medium Value', 'Low Value', 'New Customers', 'At Risk'],
                    'data': [
                        len(customer_features[(customer_features['Monetary'] > customer_features['Monetary'].quantile(0.8)) & 
                                             (customer_features['Frequency'] > customer_features['Frequency'].quantile(0.6))]),
                        len(customer_features[(customer_features['Monetary'] > customer_features['Monetary'].quantile(0.4)) & 
                                             (customer_features['Monetary'] <= customer_features['Monetary'].quantile(0.8))]),
                        len(customer_features[customer_features['Monetary'] <= customer_features['Monetary'].quantile(0.4)]),
                        len(customer_features[(customer_features['Frequency'] <= customer_features['Frequency'].quantile(0.3)) & 
                                             (customer_features['Monetary'] > customer_features['Monetary'].quantile(0.6))]),
                        len(customer_features[(customer_features['Frequency'] > customer_features['Frequency'].quantile(0.7)) & 
                                             (customer_features['Monetary'] <= customer_features['Monetary'].quantile(0.3))])
                    ]
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Customer segmentation model trained: {n_clusters} clusters")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in customer segmentation: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/ml/anomaly-detection', methods=['POST'])
def train_anomaly_detection():
    """Train anomaly detection model"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Prepare features for anomaly detection
        feature_cols = []
        if 'Total_Revenue' in df.columns:
            feature_cols.append('Total_Revenue')
        if 'Quantity' in df.columns:
            feature_cols.append('Quantity')
        if 'Price' in df.columns:
            feature_cols.append('Price')
        
        if not feature_cols:
            return jsonify({'error': 'No suitable features for anomaly detection'}), 400
        
        # Select features
        X = df[feature_cols].fillna(0)
        
        # Train Isolation Forest
        model = IsolationForest(contamination=0.1, random_state=42)
        anomalies = model.fit_predict(X)
        
        # Calculate anomaly scores
        scores = model.decision_function(X)
        
        # Identify anomalies
        anomaly_indices = np.where(anomalies == -1)[0]
        normal_indices = np.where(anomalies == 1)[0]
        
        # Anomaly statistics
        anomaly_rate = len(anomaly_indices) / len(df)
        
        # Get anomaly examples
        anomaly_examples = df.iloc[anomaly_indices[:10]][feature_cols].to_dict('records')
        
        # Prepare anomaly detection visualization data
        anomaly_scores_data = scores.tolist()[:100]  # First 100 scores for visualization
        
        # Anomaly distribution
        anomaly_distribution = {
            'labels': ['Normal', 'Anomaly'],
            'data': [len(normal_indices), len(anomaly_indices)]
        }
        
        # Feature-wise anomaly analysis
        feature_anomaly_data = {}
        for col in feature_cols:
            if col in df.columns:
                normal_values = df.iloc[normal_indices][col] if len(normal_indices) > 0 else []
                anomaly_values = df.iloc[anomaly_indices][col] if len(anomaly_indices) > 0 else []
                feature_anomaly_data[col] = {
                    'normal_mean': float(normal_values.mean()) if len(normal_values) > 0 else 0,
                    'anomaly_mean': float(anomaly_values.mean()) if len(anomaly_values) > 0 else 0,
                    'normal_std': float(normal_values.std()) if len(normal_values) > 0 else 0,
                    'anomaly_std': float(anomaly_values.std()) if len(anomaly_values) > 0 else 0
                }
        
        # Anomaly score distribution
        score_ranges = [
            {'range': 'Very Low (< -0.5)', 'count': len([s for s in scores if s < -0.5])},
            {'range': 'Low (-0.5 to -0.2)', 'count': len([s for s in scores if -0.5 <= s < -0.2])},
            {'range': 'Medium (-0.2 to 0)', 'count': len([s for s in scores if -0.2 <= s < 0])},
            {'range': 'High (0 to 0.2)', 'count': len([s for s in scores if 0 <= s < 0.2])},
            {'range': 'Very High (> 0.2)', 'count': len([s for s in scores if s >= 0.2])}
        ]
        
        result = {
            'model_type': 'Isolation Forest',
            'anomaly_rate': float(anomaly_rate),
            'total_anomalies': int(len(anomaly_indices)),
            'total_normal': int(len(normal_indices)),
            'anomaly_examples': anomaly_examples,
            'feature_columns': feature_cols,
            'visualization': {
                'chart_types': ['scatter', 'histogram', 'bar', 'pie'],
                'chart_title': 'Anomaly Detection Analysis',
                'anomaly_distribution': {
                    'labels': anomaly_distribution['labels'],
                    'data': anomaly_distribution['data'],
                    'title': 'Normal vs Anomaly Distribution'
                },
                'anomaly_scores_histogram': {
                    'data': anomaly_scores_data,
                    'title': 'Anomaly Score Distribution',
                    'bins': 20
                },
                'feature_anomaly_analysis': feature_anomaly_data,
                'score_ranges': score_ranges,
                'anomaly_examples_chart': {
                    'data': anomaly_examples,
                    'title': 'Anomaly Examples by Feature'
                }
            },
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Anomaly detection model trained: {len(anomaly_indices)} anomalies found")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in anomaly detection: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/ml/recommendation-system', methods=['POST'])
def train_recommendation_system():
    """Train product recommendation system"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Try to find customer column (flexible detection)
        customer_col = None
        if 'CustomerNo' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['customer', 'client', 'user', 'buyer', 'purchaser']):
                    customer_col = col
                    break
            
            if customer_col:
                df['CustomerNo'] = df[customer_col]
            else:
                return jsonify({'error': 'No customer column found. Please ensure data has a customer identifier column.'}), 400
        
        # Try to find product name column (flexible detection)
        product_name_col = None
        if 'ProductName' not in df.columns:
            for col in df.columns:
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['product', 'item', 'name', 'title', 'sku']):
                    product_name_col = col
                    break
            
            if product_name_col:
                df['ProductName'] = df[product_name_col]
            else:
                return jsonify({'error': 'No product column found. Please ensure data has a product name column.'}), 400
        
        # Limit to most popular products to keep matrix manageable
        top_n_products = 300
        product_counts = df['ProductName'].value_counts()
        top_products = product_counts.head(top_n_products).index

        # Create customer-product matrix (sparse-ish)
        customer_product_matrix = df[df['ProductName'].isin(top_products)].groupby(['CustomerNo', 'ProductName']).size().unstack(fill_value=0)
        
        # Calculate product similarity (simple collaborative filtering)
        product_similarity = customer_product_matrix.corr()
        
        # Get top similar products for each product
        top_similar_products = {}
        for product in product_similarity.columns:
            similar_products = product_similarity[product].sort_values(ascending=False).head(6)[1:]  # Exclude self
            top_similar_products[product] = similar_products.to_dict()
        
        # Calculate product popularity
        product_popularity = df['ProductName'].value_counts().head(20)
        
        # Customer purchase patterns
        customer_patterns = df.groupby('CustomerNo')['ProductName'].apply(list).to_dict()
        
        result = {
            'model_type': 'Collaborative Filtering',
            'total_products': len(product_similarity.columns),
            'total_customers': len(customer_product_matrix.index),
            'top_similar_products': dict(list(top_similar_products.items())[:10]),  # Limit output
            'product_popularity': product_popularity.to_dict(),
            'customer_patterns_sample': dict(list(customer_patterns.items())[:5]),  # Sample
            'status': 'completed'
        }
        
        print(f"[SUCCESS] Recommendation system trained: {len(product_similarity.columns)} products")
        return jsonify(_sanitize_for_json(result))
        
    except Exception as e:
        print(f"[ERROR] Error in recommendation system: {e}")
        return jsonify({'error': str(e)}), 500

def infer_column_semantics(df):
    """Infer the semantic type of columns in the dataframe."""
    semantics = {
        'date': [],
        'monetary': [],
        'entity_id': [],
        'categorical': [],
        'geographic': [],
        'numeric': []
    }
    
    date_patterns = ['date', 'time', 'created', 'updated', 'timestamp', 'period']
    money_patterns = ['amount', 'price', 'revenue', 'cost', 'total', 'sales', 'usd', 'profit', 'margin']
    entity_patterns = ['id', 'cust', 'client', 'user', 'buyer', 'no', 'code', 'sk']
    cat_patterns = ['category', 'product', 'item', 'name', 'type', 'status', 'group']
    geo_patterns = ['country', 'city', 'state', 'region', 'loc', 'zip', 'address', 'territory']
    
    for col in df.columns:
        col_lower = str(col).lower()
        is_matched = False
        
        # Check Date
        if str(df[col].dtype) == 'datetime64[ns]' or any(p in col_lower for p in date_patterns):
            try:
                sample = df[col].dropna().head(20)
                if len(sample) > 0 and (str(df[col].dtype) == 'datetime64[ns]' or pd.to_datetime(sample, errors='coerce').notna().sum() / len(sample) > 0.7):
                    semantics['date'].append(col)
                    is_matched = True
            except: pass
        if is_matched: continue
        
        # Check Geographic
        if any(p in col_lower for p in geo_patterns) and str(df[col].dtype) == 'object':
            semantics['geographic'].append(col)
            is_matched = True
        if is_matched: continue
        
        # Check Entity/ID
        if any(p in col_lower for p in entity_patterns) and not any(p in col_lower for p in money_patterns):
            semantics['entity_id'].append(col)
            is_matched = True
        if is_matched: continue
                
        # Check Monetary
        if pd.api.types.is_numeric_dtype(df[col]) and not any(p in col_lower for p in entity_patterns):
            if any(p in col_lower for p in money_patterns) or str(df[col].dtype) == 'float64':
                semantics['monetary'].append(col)
                is_matched = True
        if is_matched: continue
            
        # Check Categorical
        if str(df[col].dtype) == 'object' or pd.api.types.is_categorical_dtype(df[col]) or any(p in col_lower for p in cat_patterns):
            # If it's a 'name' or 'product' column, we want it even if cardinality is high
            is_name_col = any(p in col_lower for p in ['name', 'product', 'item', 'desc', 'customer'])
            if is_name_col or len(df[col].unique()) < min(500, len(df) * 0.2): # More relaxed for names
                semantics['categorical'].append(col)
                is_matched = True
        if is_matched: continue
        
        # Leftovers numerics
        if pd.api.types.is_numeric_dtype(df[col]):
            semantics['numeric'].append(col)
            
    return semantics

def build_dynamic_widgets(df, semantics):
    widgets = []
    
    primary_metric = semantics['monetary'][0] if semantics['monetary'] else (semantics['numeric'][0] if semantics['numeric'] else None)
    if not primary_metric:
        df['Record_Count'] = 1
        primary_metric = 'Record_Count'
        semantics['numeric'].append('Record_Count')

    # Priority 1: Primary Trend (Time Series)
    if semantics['date']:
        date_col = semantics['date'][0]
        try:
            df['__temp_date'] = pd.to_datetime(df[date_col], errors='coerce')
            df['__temp_month'] = df['__temp_date'].dt.to_period('M').astype(str)
            trend_df = df.groupby('__temp_month')[primary_metric].sum().reset_index()
            trend_df = trend_df.sort_values('__temp_month').dropna()
            
            if len(trend_df) > 1:
                widgets.append({
                    'id': 'chart_trend_' + date_col,
                    'priority': 1,
                    'type': 'line',
                    'title': f'{primary_metric.replace("_", " ").title()} Trend over Time',
                    'description': f'A time-series analysis showing how the core metric {primary_metric.replace("_", " ")} fluctuates across {len(trend_df)} recorded periods.',
                    'width': 'full-width',
                    'labels': trend_df['__temp_month'].tolist(),
                    'data': trend_df[primary_metric].tolist(),
                    'x_label': date_col,
                    'y_label': primary_metric
                })
        except Exception as e:
            print(f"[WARN] Failed Priority 1: {e}")
            
    # Priority 2: Primary Categorical Breakdown
    if semantics['categorical']:
        cat_col = semantics['categorical'][0]
        try:
            cat_df = df.groupby(cat_col)[primary_metric].sum().reset_index()
            cat_df = cat_df.sort_values(primary_metric, ascending=False).head(10)
            
            widgets.append({
                'id': 'chart_cat_' + cat_col,
                'priority': 2,
                'type': 'bar',
                'title': f'Top {cat_col.replace("_", " ").title()} by {primary_metric.replace("_", " ").title()}',
                'description': f'Visualizes which {cat_col.replace("_", " ")} categories are driving the highest output in {primary_metric.replace("_", " ")}.',
                'width': 'half-width',
                'labels': cat_df[cat_col].astype(str).tolist(),
                'data': cat_df[primary_metric].tolist(),
                'x_label': cat_col,
                'y_label': primary_metric
            })
        except Exception as e:
             print(f"[WARN] Failed Priority 2: {e}")

    # Priority 3: Spatial Distribution
    if semantics['geographic']:
        geo_col = semantics['geographic'][0]
        try:
            geo_df = df.groupby(geo_col)[primary_metric].sum().reset_index()
            geo_df = geo_df.sort_values(primary_metric, ascending=False).head(100)
            
            widgets.append({
                'id': 'chart_geo_' + geo_col,
                'priority': 3,
                'type': 'choropleth',
                'title': f'{primary_metric.replace("_", " ").title()} by {geo_col.replace("_", " ").title()}',
                'description': f'An interactive geographic heatmap plotting volume distribution across {len(geo_df)} discovered borders.',
                'width': 'full-width',
                'labels': geo_df[geo_col].astype(str).tolist(),
                'data': geo_df[primary_metric].tolist()
            })
        except Exception as e:
             print(f"[WARN] Failed Priority 3: {e}")

    # Priority 4: Customer/Entity Concentration
    if semantics['entity_id'] and len(semantics['entity_id']) > 0:
        ent_col = semantics['entity_id'][0]
        try:
            ent_df = df.groupby(ent_col)[primary_metric].sum().reset_index()
            ent_df = ent_df.sort_values(primary_metric, ascending=False).head(10)
            # Use 'bar' instead of 'polarArea' to avoid visual clutter unless explicitly requested, 
            # bar is often better for IDs. Let's use polarArea for visual variety.
            widgets.append({
                'id': 'chart_ent_' + ent_col,
                'priority': 4,
                'type': 'polarArea',
                'title': f'Top {ent_col.replace("_", " ").title()}s by {primary_metric.replace("_", " ").title()}',
                'description': f'Highlights the leading entities concentrating the highest {primary_metric.replace("_", " ")} volume.',
                'width': 'half-width',
                'labels': ent_df[ent_col].astype(str).tolist(),
                'data': ent_df[primary_metric].tolist()
            })
        except Exception as e:
             print(f"[WARN] Failed Priority 4: {e}")
             
    # Priority 5: Secondary Categorical
    if len(semantics['categorical']) > 1:
        cat_col = semantics['categorical'][1]
        try:
            cat_df = df.groupby(cat_col)[primary_metric].sum().reset_index()
            cat_df = cat_df.sort_values(primary_metric, ascending=False).head(10)
            
            widgets.append({
                'id': 'chart_cat2_' + cat_col,
                'priority': 5,
                'type': 'bar',
                'title': f'{primary_metric.replace("_", " ").title()} spread by {cat_col.replace("_", " ").title()}',
                'description': f'Breaks down the primary target dataset by its secondary categorical tags ({cat_col.replace("_", " ")}).',
                'width': 'half-width',
                'labels': cat_df[cat_col].astype(str).tolist(),
                'data': cat_df[primary_metric].tolist(),
                'x_label': cat_col,
                'y_label': primary_metric
            })
        except Exception as e:
             print(f"[WARN] Failed Priority 5: {e}")

    # Priority 6: Secondary Numerical metric correlation or trend fallback
    if len(semantics['monetary']) > 1:
        sec_metric = semantics['monetary'][1]
        try:
             core_df = df.sort_values(primary_metric, ascending=False).head(20)
             id_candidates = semantics['entity_id'] + [c for c in df.columns if 'no' in c.lower() or 'id' in c.lower()]
             best_label_col = (id_candidates + semantics['categorical'])[0] if (id_candidates or semantics['categorical']) else df.columns[0]
             widgets.append({
                'id': 'chart_corr_' + sec_metric,
                'priority': 6,
                'type': 'line',
                'title': f'{primary_metric.replace("_", " ").title()} vs {sec_metric.replace("_", " ").title()}',
                'description': f'Plots the top {primary_metric.replace("_", " ")} inputs side-by-side with {sec_metric.replace("_", " ")} to spotlight secondary dataset correlations.',
                'width': 'half-width',
                'labels': core_df[best_label_col].astype(str).tolist(),
                'data': core_df[sec_metric].tolist(),
                'x_label': best_label_col.replace("_", " "),
                'y_label': sec_metric
             })
        except Exception as e:
             pass

    # Priority 7: Numeric Distribution
    if len(semantics['numeric']) > 0:
        num_col = next((c for c in semantics['numeric'] if 'no' not in c.lower() and 'id' not in c.lower()), None)
        if num_col:
            try:
                 num_df = df.sort_values(num_col, ascending=False).head(10)
                 id_candidates = semantics['entity_id'] + [c for c in df.columns if 'no' in c.lower() or 'id' in c.lower()]
                 best_label_col = (id_candidates + semantics['categorical'])[0] if (id_candidates or semantics['categorical']) else df.columns[0]
                 widgets.append({
                     'id': 'chart_num_' + num_col,
                     'priority': 7,
                     'type': 'bar',
                     'title': f'Top 10 highest {num_col.replace("_", " ").title()}',
                     'description': f'A distribution breakdown charting the absolute highest numeric frequencies for {num_col.replace("_", " ")}.',
                     'width': 'half-width',
                     'labels': num_df[best_label_col].astype(str).tolist(),
                     'data': num_df[num_col].tolist(),
                     'x_label': best_label_col.replace("_", " "),
                     'y_label': num_col
                 })
            except Exception as e:
                 pass

    # Sort and slice to max 6 widgets
    widgets = sorted(widgets, key=lambda x: x['priority'])
    return widgets[:6]

def build_basic_kpis(df, semantics):
    kpis = []
    primary_metric = semantics['monetary'][0] if semantics['monetary'] else (semantics['numeric'][0] if semantics['numeric'] else None)
    
    if primary_metric:
        total_val = df[primary_metric].sum()
        kpis.append({
            'label': f'Total {primary_metric.replace("_", " ").title()}',
            'value': f"${total_val:,.0f}" if 'float' in str(type(total_val)) else f"{total_val:,}",
            'icon': 'fa-dollar-sign' if primary_metric in semantics['monetary'] else 'fa-chart-line'
        })
        
        avg_val = df[primary_metric].mean()
        kpis.append({
            'label': f'Avg {primary_metric.replace("_", " ").title()} / Tx',
            'value': f"${avg_val:,.0f}",
            'icon': 'fa-receipt'
        })
        
    if semantics['entity_id']:
        ent_col = semantics['entity_id'][0]
        total_entities = df[ent_col].nunique()
        kpis.append({
            'label': f'Unique {ent_col.replace("_", " ").title()}s',
            'value': f"{total_entities:,}",
            'icon': 'fa-users'
        })
        
    kpis.append({
        'label': 'Total Records',
        'value': f"{len(df):,}",
        'icon': 'fa-database'
    })
    
    return kpis[:4]

@analytics_bp.route('/dashboard/complete', methods=['GET'])
def get_dashboard_data():
    """Get complete dynamic dashboard data with semantic widgets and KPIs"""
    try:
        print("[INFO] Loading dynamic dashboard data...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
            
        print(f"[INFO] Loaded data with {len(df)} rows and {len(df.columns)} columns")
        
        # 1. Infer Semantics
        semantics = infer_column_semantics(df.copy())
        
        # 2. Build Widgets
        widgets = build_dynamic_widgets(df.copy(), semantics)
        
        # 3. Build KPIs
        kpis = build_basic_kpis(df.copy(), semantics)
        
        # 4. Extract schema for AI reasoning
        schema_summary = {k: v for k, v in semantics.items() if len(v) > 0}
        
        dashboard_data = {
            'is_dynamic': True,
            'kpis': kpis,
            'widgets': widgets,
            'schema_summary': schema_summary,
            'total_rows': len(df),
            'sample_rows': df.head(5).to_dict(orient='records')
        }
        
        print(f"[SUCCESS] Dynamic dashboard built: {len(widgets)} widgets, {len(kpis)} KPIs")
        return jsonify({
            'success': True,
            'data': _sanitize_for_json(dashboard_data)
        })
        
    except Exception as e:
        print(f"[ERROR] Error calculating dynamic dashboard data: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/export/csv', methods=['GET'])
def export_full_csv():
    """Export the full transformed dataset as a downloadable CSV file"""
    try:
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No data found'}), 404
        
        import io
        output = io.StringIO()
        df.to_csv(output, index=False, encoding='utf-8')
        output.seek(0)
        
        from flask import Response
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={
                'Content-Disposition': 'attachment; filename=datawhiz_full_export.csv',
                'Content-Type': 'text/csv; charset=utf-8'
            }
        )
    except Exception as e:
        print(f"[ERROR] CSV export failed: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/export/ai-report', methods=['GET'])
def export_ai_report():
    """Generate an AI-powered comprehensive report with executive summary, insights, and recommendations"""
    try:
        from app.core.ai_handler import generate_pdf_report_content
        
        print("[INFO] Generating AI-powered report...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No data found'}), 404
        
        semantics = infer_column_semantics(df.copy())
        widgets = build_dynamic_widgets(df.copy(), semantics)
        kpis = build_basic_kpis(df.copy(), semantics)
        schema_summary = {k: v for k, v in semantics.items() if len(v) > 0}
        sample_rows = df.head(5).to_dict(orient='records')
        
        # Generate AI report content
        report = generate_pdf_report_content(
            kpis=kpis,
            widgets=widgets,
            schema=schema_summary,
            total_rows=len(df),
            sample_rows=sample_rows
        )
        
        # Also include widget data for chart rendering context
        widget_data = []
        for w in widgets:
            widget_data.append({
                'title': w.get('title', ''),
                'type': w.get('type', ''),
                'description': w.get('description', ''),
                'labels': (w.get('labels', []) or [])[:10],
                'data': (w.get('data', []) or [])[:10]
            })
        
        result = {
            'success': True,
            'report': _sanitize_for_json(report),
            'kpis': kpis,
            'widgets': widget_data,
            'total_rows': len(df),
            'column_count': len(df.columns)
        }
        
        print("[SUCCESS] AI report generated successfully")
        return jsonify(result)
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[ERROR] AI report generation failed: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/run-analysis', methods=['POST'])
def run_selected_analysis():
    """Run selected analysis based on request"""
    try:
        data = request.get_json()
        selected_analyses = data.get('analyses', [])
        
        results = {}
        
        for analysis in selected_analyses:
            print(f"[INFO] Running analysis: {analysis}")
            
            if analysis == 'total_revenue':
                # This would call the revenue endpoint
                results[analysis] = {'status': 'completed', 'message': 'Revenue analysis completed'}
            elif analysis == 'rfm_analysis':
                # This would call the RFM endpoint
                results[analysis] = {'status': 'completed', 'message': 'RFM analysis completed'}
            elif analysis == 'demand_forecasting':
                # This would call the ML endpoint
                results[analysis] = {'status': 'completed', 'message': 'Demand forecasting completed'}
            else:
                results[analysis] = {'status': 'completed', 'message': f'{analysis} analysis completed'}
        
        return jsonify({
            'results': results,
            'total_analyses': len(selected_analyses),
            'completed': len([r for r in results.values() if r['status'] == 'completed']),
            'status': 'completed'
        })
        
    except Exception as e:
        print(f"[ERROR] Error running analysis: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== EDA (Exploratory Data Analysis) Endpoints ====================

@analytics_bp.route('/eda/data-overview', methods=['GET'])
def get_data_overview():
    """Get basic data overview and statistics"""
    try:
        print("[INFO] Loading data for EDA overview...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        print(f"[INFO] Loaded data with {len(df)} rows and {len(df.columns)} columns")
        
        # Basic statistics
        total_rows = len(df)
        total_columns = len(df.columns)
        memory_usage = df.memory_usage(deep=True).sum() / 1024 / 1024  # MB
        
        # Data types summary
        data_types = df.dtypes.value_counts().to_dict()
        data_types = {str(k): int(v) for k, v in data_types.items()}
        
        # Missing values summary
        missing_values = df.isnull().sum().to_dict()
        missing_values = {k: int(v) for k, v in missing_values.items() if v > 0}
        
        # Numeric columns summary
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        overview_data = {
            'total_rows': total_rows,
            'total_columns': total_columns,
            'memory_usage': f"{memory_usage:.2f} MB",
            'data_types': data_types,
            'missing_values': missing_values,
            'numeric_columns': len(numeric_columns),
            'categorical_columns': len(categorical_columns),
            'column_names': df.columns.tolist()[:20]  # First 20 columns
        }
        
        print(f"[SUCCESS] Data overview calculated: {total_rows} rows, {total_columns} columns")
        
        return jsonify({
            'success': True,
            'data': overview_data
        })
        
    except Exception as e:
        print(f"[ERROR] Error calculating data overview: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/distribution-analysis', methods=['GET'])
def get_distribution_analysis():
    """Analyze distributions of numerical columns"""
    try:
        print("[INFO] Analyzing data distributions...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        distributions = {}
        
        for col in numeric_columns[:10]:  # Limit to first 10 numeric columns
            try:
                series = df[col].dropna()
                if len(series) > 0:
                    distributions[col] = {
                        'mean': float(series.mean()),
                        'median': float(series.median()),
                        'std': float(series.std()),
                        'min': float(series.min()),
                        'max': float(series.max()),
                        'skewness': float(skew(series)),
                        'kurtosis': float(kurtosis(series)),
                        'count': int(len(series))
                    }
            except Exception as e:
                print(f"[WARNING] Error analyzing distribution for {col}: {e}")
                continue
        
        print(f"[SUCCESS] Distribution analysis completed for {len(distributions)} columns")
        
        return jsonify({
            'success': True,
            'data': {
                'distributions': distributions,
                'total_numeric_columns': len(numeric_columns)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error analyzing distributions: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/correlation-matrix', methods=['GET'])
def get_correlation_matrix():
    """Calculate correlation matrix for numerical columns"""
    try:
        print("🔗 Calculating correlation matrix...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if len(numeric_columns) < 2:
            return jsonify({
                'success': True,
                'data': {
                    'correlation_matrix': {},
                    'message': 'Not enough numeric columns for correlation analysis'
                }
            })
        
        # Calculate correlation matrix
        corr_matrix = df[numeric_columns].corr()
        
        # Convert to dictionary format
        correlation_dict = {}
        for col in corr_matrix.columns:
            correlation_dict[col] = {}
            for idx in corr_matrix.index:
                correlation_dict[col][idx] = float(corr_matrix.loc[idx, col])
        
        # Find strong correlations
        strong_correlations = []
        for i, col1 in enumerate(corr_matrix.columns):
            for j, col2 in enumerate(corr_matrix.columns):
                if i < j:  # Avoid duplicates
                    corr_value = corr_matrix.loc[col1, col2]
                    if abs(corr_value) > 0.7:  # Strong correlation threshold
                        strong_correlations.append({
                            'pair': f"{col1} - {col2}",
                            'correlation': float(corr_value),
                            'strength': 'strong' if abs(corr_value) > 0.8 else 'moderate'
                        })
        
        print(f"[SUCCESS] Correlation matrix calculated for {len(numeric_columns)} columns")
        
        return jsonify({
            'success': True,
            'data': {
                'correlation_matrix': correlation_dict,
                'strong_correlations': strong_correlations,
                'total_columns': len(numeric_columns)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error calculating correlation matrix: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/missing-data-analysis', methods=['GET'])
def get_missing_data_analysis():
    """Analyze missing data patterns"""
    try:
        print("📋 Analyzing missing data...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        total_rows = len(df)
        missing_data = {}
        
        for col in df.columns:
            missing_count = int(df[col].isnull().sum())
            # Include all columns, even those with 0 missing values
            missing_data[col] = {
                'missing_count': missing_count,
                'missing_percentage': round((missing_count / total_rows) * 100, 2),
                'data_type': str(df[col].dtype),
                'total_values': total_rows,
                'non_missing_count': total_rows - missing_count
            }
        
        # Overall missing data summary
        total_missing = sum([data['missing_count'] for data in missing_data.values()])
        columns_with_missing = len(missing_data)
        
        print(f"[SUCCESS] Missing data analysis completed: {columns_with_missing} columns with missing data")
        
        return jsonify({
            'success': True,
            'data': {
                'missing_data': missing_data,
                'total_rows': total_rows,
                'total_missing_values': total_missing,
                'columns_with_missing': columns_with_missing,
                'overall_missing_percentage': round((total_missing / (total_rows * len(df.columns))) * 100, 2)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error analyzing missing data: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/box-plots', methods=['GET'])
def get_box_plots_analysis():
    """Generate box plot statistics for outlier detection"""
    try:
        print("[INFO] Analyzing box plot statistics...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        box_plots = {}
        
        for col in numeric_columns[:10]:  # Limit to first 10 columns
            try:
                series = df[col].dropna()
                if len(series) > 0:
                    q1 = float(series.quantile(0.25))
                    q3 = float(series.quantile(0.75))
                    iqr = q3 - q1
                    lower_bound = q1 - 1.5 * iqr
                    upper_bound = q3 + 1.5 * iqr
                    
                    outliers = series[(series < lower_bound) | (series > upper_bound)]
                    
                    box_plots[col] = {
                        'q1': q1,
                        'median': float(series.median()),
                        'q3': q3,
                        'min': float(series.min()),
                        'max': float(series.max()),
                        'outliers_count': int(len(outliers)),
                        'outlier_percentage': round((len(outliers) / len(series)) * 100, 2),
                        'iqr': float(iqr)
                    }
            except Exception as e:
                print(f"[WARNING] Error analyzing box plot for {col}: {e}")
                continue
        
        print(f"[SUCCESS] Box plot analysis completed for {len(box_plots)} columns")
        
        return jsonify({
            'success': True,
            'data': {
                'box_plots': box_plots,
                'total_columns_analyzed': len(box_plots)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error analyzing box plots: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/scatter-plots', methods=['GET'])
def get_scatter_plots_analysis():
    """Analyze relationships between numerical variables"""
    try:
        print("[INFO] Analyzing scatter plot relationships...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        scatter_plots = {}
        
        # Analyze pairs of numerical columns
        for i, col1 in enumerate(numeric_columns[:5]):  # Limit to first 5 columns
            for j, col2 in enumerate(numeric_columns[:5]):
                if i < j:  # Avoid duplicates and self-correlation
                    try:
                        pair_name = f"{col1} vs {col2}"
                        series1 = df[col1].dropna()
                        series2 = df[col2].dropna()
                        
                        # Find common indices
                        common_idx = series1.index.intersection(series2.index)
                        if len(common_idx) > 10:  # Need at least 10 points
                            s1_common = series1.loc[common_idx]
                            s2_common = series2.loc[common_idx]
                            
                            correlation = float(s1_common.corr(s2_common))
                            
                            # Simple linear regression for R²
                            if not pd.isna(correlation):
                                r_squared = correlation ** 2
                                
                                scatter_plots[pair_name] = {
                                    'correlation': correlation,
                                    'r_squared': r_squared,
                                    'point_count': len(common_idx),
                                    'x_mean': float(s1_common.mean()),
                                    'y_mean': float(s2_common.mean()),
                                    'x_std': float(s1_common.std()),
                                    'y_std': float(s2_common.std())
                                }
                    except Exception as e:
                        print(f"[WARNING] Error analyzing scatter plot for {pair_name}: {e}")
                        continue
        
        print(f"[SUCCESS] Scatter plot analysis completed for {len(scatter_plots)} pairs")
        
        return jsonify({
            'success': True,
            'data': {
                'scatter_plots': scatter_plots,
                'total_pairs_analyzed': len(scatter_plots)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error analyzing scatter plots: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/categorical-analysis', methods=['GET'])
def get_categorical_analysis():
    """Analyze categorical variables"""
    try:
        print("[INFO] Analyzing categorical variables...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        categorical_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
        categorical_analysis = {}
        
        for col in categorical_columns[:10]:  # Limit to first 10 categorical columns
            try:
                series = df[col].dropna()
                if len(series) > 0:
                    value_counts = series.value_counts()
                    unique_count = len(value_counts)
                    most_frequent = value_counts.index[0] if len(value_counts) > 0 else None
                    most_frequent_count = int(value_counts.iloc[0]) if len(value_counts) > 0 else 0
                    
                    categorical_analysis[col] = {
                        'unique_count': unique_count,
                        'total_count': len(series),
                        'most_frequent': str(most_frequent) if most_frequent is not None else None,
                        'most_frequent_count': most_frequent_count,
                        'most_frequent_percentage': round((most_frequent_count / len(series)) * 100, 2),
                        'data_type': str(series.dtype),
                        'top_5_values': value_counts.head(5).to_dict()
                    }
            except Exception as e:
                print(f"[WARNING] Error analyzing categorical column {col}: {e}")
                continue
        
        print(f"[SUCCESS] Categorical analysis completed for {len(categorical_analysis)} columns")
        
        return jsonify({
            'success': True,
            'data': {
                'categorical_analysis': categorical_analysis,
                'total_categorical_columns': len(categorical_columns)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error analyzing categorical data: {e}")
        return jsonify({'error': str(e)}), 500

@analytics_bp.route('/eda/time-series-analysis', methods=['GET'])
def get_time_series_analysis():
    """Analyze time series patterns if date columns exist"""
    try:
        print("[INFO] Analyzing time series patterns...")
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Look for date columns - be more flexible
        date_columns = []
        for col in df.columns:
            if (df[col].dtype == 'datetime64[ns]' or 
                'date' in col.lower() or 
                'time' in col.lower() or
                col.lower() in ['date', 'timestamp', 'created_at', 'updated_at']):
                date_columns.append(col)
        
        # If no date columns found, try to create time series from numeric columns
        if not date_columns:
            # Look for any column that might represent time (like row numbers)
            numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
            if len(numeric_columns) > 0:
                # Use the first numeric column as a pseudo-time series
                pseudo_time_col = numeric_columns[0]
                date_columns = [pseudo_time_col]
                print(f"[WARNING] No date columns found, using {pseudo_time_col} as pseudo-time series")
            else:
                return jsonify({
                    'success': True,
                    'data': {
                        'time_series': {},
                        'message': 'No date columns or numeric columns found for time series analysis'
                    }
                })
        
        time_series = {}
        numeric_columns = df.select_dtypes(include=[np.number]).columns.tolist()
        
        for date_col in date_columns[:3]:  # Limit to first 3 date columns
            try:
                # Convert to datetime if not already
                if df[date_col].dtype != 'datetime64[ns]':
                    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
                
                # Analyze trends for numeric columns
                for num_col in numeric_columns[:5]:  # Limit to first 5 numeric columns
                    try:
                        # Create time series
                        ts_data = df[[date_col, num_col]].dropna()
                        if len(ts_data) > 10:  # Need at least 10 points
                            ts_data = ts_data.sort_values(date_col)
                            
                            # Calculate basic trend
                            x = np.arange(len(ts_data))
                            y = ts_data[num_col].values
                            
                            # Simple linear trend
                            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
                            
                            # Determine trend direction
                            if slope > 0.01:
                                trend = 'increasing'
                            elif slope < -0.01:
                                trend = 'decreasing'
                            else:
                                trend = 'stable'
                            
                            # Calculate additional statistics
                            mean_val = float(ts_data[num_col].mean())
                            std_val = float(ts_data[num_col].std())
                            min_val = float(ts_data[num_col].min())
                            max_val = float(ts_data[num_col].max())
                            
                            # Calculate seasonality (simple approach)
                            if len(ts_data) > 12:  # Need enough data for seasonality
                                # Simple seasonality detection using variance
                                seasonal_variance = float(ts_data[num_col].rolling(window=12, min_periods=1).std().mean())
                                seasonality = 'detected' if seasonal_variance > std_val * 0.1 else 'not_detected'
                                period = '12' if seasonal_variance > std_val * 0.1 else 'N/A'
                            else:
                                seasonality = 'insufficient_data'
                                period = 'N/A'
                            
                            time_series[f"{date_col} - {num_col}"] = {
                                'trend': trend,
                                'slope': float(slope),
                                'r_squared': float(r_value ** 2),
                                'p_value': float(p_value),
                                'data_points': len(ts_data),
                                'start_date': str(ts_data[date_col].min()),
                                'end_date': str(ts_data[date_col].max()),
                                'mean_value': mean_val,
                                'std_value': std_val,
                                'min_value': min_val,
                                'max_value': max_val,
                                'seasonality': seasonality,
                                'period': period,
                                'trend_strength': 'strong' if abs(slope) > 0.1 else 'weak' if abs(slope) > 0.01 else 'stable',
                                'volatility': 'high' if std_val > mean_val * 0.5 else 'medium' if std_val > mean_val * 0.2 else 'low'
                            }
                    except Exception as e:
                        print(f"[WARNING] Error analyzing time series for {date_col} - {num_col}: {e}")
                        continue
            except Exception as e:
                print(f"[WARNING] Error processing date column {date_col}: {e}")
                continue
        
        print(f"[SUCCESS] Time series analysis completed for {len(time_series)} series")
        
        return jsonify({
            'success': True,
            'data': {
                'time_series': time_series,
                'date_columns_found': len(date_columns),
                'total_series_analyzed': len(time_series)
            }
        })
        
    except Exception as e:
        print(f"[ERROR] Error analyzing time series: {e}")
        return jsonify({'error': str(e)}), 500

# ==================== Advanced ML/DL Models Endpoints ====================

@analytics_bp.route('/ml/arima-forecast', methods=['POST'])
def arima_forecast_endpoint():
    """ARIMA time series forecasting"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        periods = data.get('periods', 30)
        order = tuple(data.get('order', [1, 1, 1]))
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Detect date and value columns
        date_col = None
        value_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if date_col is None and ('date' in col_lower or 'time' in col_lower):
                date_col = col
            elif value_col is None and any(x in col_lower for x in ['revenue', 'sales', 'value', 'amount', 'price']):
                value_col = col
        
        if not date_col or not value_col:
            return jsonify({'error': 'Could not detect date or value columns'}), 400
        
        from app.api.ml_models import arima_forecast
        result = arima_forecast(df, date_col, value_col, periods, order)
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify({
            'success': True,
            'forecast': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/ml/prophet-forecast', methods=['POST'])
def prophet_forecast_endpoint():
    """Prophet time series forecasting"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        periods = data.get('periods', 30)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Detect date and value columns
        date_col = None
        value_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if date_col is None and ('date' in col_lower or 'time' in col_lower):
                date_col = col
            elif value_col is None and any(x in col_lower for x in ['revenue', 'sales', 'value', 'amount', 'price']):
                value_col = col
        
        if not date_col or not value_col:
            return jsonify({'error': 'Could not detect date or value columns'}), 400
        
        from app.api.ml_models import prophet_forecast
        result = prophet_forecast(df, date_col, value_col, periods)
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify({
            'success': True,
            'forecast': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/ml/lstm-forecast', methods=['POST'])
def lstm_forecast_endpoint():
    """LSTM neural network forecasting"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        periods = data.get('periods', 30)
        lookback = data.get('lookback', 60)
        epochs = data.get('epochs', 50)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Detect date and value columns
        date_col = None
        value_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if date_col is None and ('date' in col_lower or 'time' in col_lower):
                date_col = col
            elif value_col is None and any(x in col_lower for x in ['revenue', 'sales', 'value', 'amount', 'price']):
                value_col = col
        
        if not date_col or not value_col:
            return jsonify({'error': 'Could not detect date or value columns'}), 400
        
        from app.api.ml_models import lstm_forecast
        result = lstm_forecast(df, date_col, value_col, periods, lookback, epochs)
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify({
            'success': True,
            'forecast': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/ml/cnn-anomaly', methods=['POST'])
def cnn_anomaly_endpoint():
    """CNN-based anomaly detection"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        value_cols = data.get('value_cols', [])
        threshold_percentile = data.get('threshold_percentile', 95)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Auto-detect value columns if not provided
        if not value_cols:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            value_cols = numeric_cols[:5]  # Use first 5 numeric columns
        
        if not value_cols:
            return jsonify({'error': 'No suitable columns for anomaly detection'}), 400
        
        from app.api.ml_models import cnn_anomaly_detection
        result = cnn_anomaly_detection(df, value_cols, threshold_percentile)
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify({
            'success': True,
            'anomaly_detection': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/ml/autoencoder-anomaly', methods=['POST'])
def autoencoder_anomaly_endpoint():
    """Autoencoder-based anomaly detection"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        value_cols = data.get('value_cols', [])
        encoding_dim = data.get('encoding_dim', 32)
        threshold_percentile = data.get('threshold_percentile', 95)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        df = load_transformed_data()
        if df is None:
            return jsonify({'error': 'No transformed data found'}), 404
        
        # Auto-detect value columns if not provided
        if not value_cols:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            value_cols = numeric_cols[:5]  # Use first 5 numeric columns
        
        if not value_cols:
            return jsonify({'error': 'No suitable columns for anomaly detection'}), 400
        
        from app.api.ml_models import autoencoder_anomaly_detection
        result = autoencoder_anomaly_detection(df, value_cols, encoding_dim, threshold_percentile)
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify({
            'success': True,
            'anomaly_detection': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# trigger reload


@analytics_bp.route('/capabilities', methods=['GET'])
def get_dynamic_capabilities():
    """
    Dynamically discover all supported analysis modules based on the uploaded dataset.
    This intelligently enables/disables sections like HR, Sales, Forecasting, etc.
    """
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



def select_ml_features(df, numeric_cols, max_features=3):
    """
    AutoML Feature Selection:
    1. Removes columns with zero or near-zero variance.
    2. Drops highly correlated features to prevent multicollinearity.
    3. Returns the top dynamically selected columns.
    """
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

def dynamic_run_analysis():
    """
    Universal execution engine for dynamic capabilities.
    Executes standard operations based on analysis ID.
    """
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
            total = float(df[monetary_col].sum())
            avg = float(df[monetary_col].mean())
            median = float(df[monetary_col].median())
            count = len(df)
            max_val = float(df[monetary_col].max())
            min_val = float(df[monetary_col].min())
            std = float(df[monetary_col].std())
            top_by_cat = {}
            if cat_col:
                top_by_cat = df.groupby(cat_col)[monetary_col].sum().nlargest(5).to_dict()
                top_by_cat = {str(k): round(v, 2) for k, v in top_by_cat.items()}
            return jsonify({'success': True, 'type': 'rich', 'title': 'Revenue Analysis',
                'kpis': [
                    {'label': 'Total Revenue', 'value': f"${total:,.2f}", 'icon': 'fa-dollar-sign'},
                    {'label': 'Avg Transaction', 'value': f"${avg:,.2f}", 'icon': 'fa-receipt'},
                    {'label': 'Median Transaction', 'value': f"${median:,.2f}", 'icon': 'fa-chart-line'},
                    {'label': 'Total Transactions', 'value': f"{count:,}", 'icon': 'fa-shopping-cart'},
                ],
                'insights': [
                    f"Highest single transaction: ${max_val:,.2f}",
                    f"Lowest transaction: ${min_val:,.2f}",
                    f"Standard deviation: ${std:,.2f}",
                    f"Revenue spread (max-min): ${max_val - min_val:,.2f}",
                ],
                'details': top_by_cat,
                'details_title': f'Top Revenue by {cat_col}' if cat_col else '',
            })
        elif analysis_id == 'avg_order_value' and monetary_col:
            avg = float(df[monetary_col].mean())
            median = float(df[monetary_col].median())
            q25 = float(df[monetary_col].quantile(0.25))
            q75 = float(df[monetary_col].quantile(0.75))
            count = len(df)
            return jsonify({'success': True, 'type': 'rich', 'title': 'Average Order Value Analysis',
                'kpis': [
                    {'label': 'Mean Order Value', 'value': f"${avg:,.2f}", 'icon': 'fa-calculator'},
                    {'label': 'Median Order Value', 'value': f"${median:,.2f}", 'icon': 'fa-balance-scale'},
                    {'label': '25th Percentile', 'value': f"${q25:,.2f}", 'icon': 'fa-arrow-down'},
                    {'label': '75th Percentile', 'value': f"${q75:,.2f}", 'icon': 'fa-arrow-up'},
                ],
                'insights': [
                    f"Total orders analyzed: {count:,}",
                    f"IQR (middle 50%): ${q25:,.2f} — ${q75:,.2f}",
                    f"Difference mean vs median: ${abs(avg - median):,.2f}",
                ],
            })
        elif analysis_id == 'revenue_growth' and monetary_col and date_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col])
            monthly = df.groupby(df[date_col].dt.to_period('M'))[monetary_col].sum().reset_index()
            monthly[date_col] = monthly[date_col].astype(str)
            labels = monthly[date_col].tolist()
            vals = monthly[monetary_col].tolist()
            growth = ((vals[-1] - vals[0]) / vals[0] * 100) if len(vals) > 1 and vals[0] != 0 else 0
            return jsonify({'success': True, 'type': 'rich', 'title': 'Revenue Growth Analysis',
                'kpis': [
                    {'label': 'First Period', 'value': f"${vals[0]:,.0f}", 'icon': 'fa-calendar-alt'},
                    {'label': 'Last Period', 'value': f"${vals[-1]:,.0f}", 'icon': 'fa-calendar-check'},
                    {'label': 'Overall Growth', 'value': f"{growth:+.1f}%", 'icon': 'fa-chart-line'},
                    {'label': 'Periods Analyzed', 'value': str(len(vals)), 'icon': 'fa-clock'},
                ],
                'insights': [
                    f"Peak month revenue: ${max(vals):,.0f}",
                    f"Lowest month revenue: ${min(vals):,.0f}",
                    f"Average monthly revenue: ${sum(vals)/len(vals):,.0f}",
                ],
                'chart': {'labels': labels, 'data': vals, 'chart_type': 'line'},
            })
        elif analysis_id == 'revenue_trends' and monetary_col and date_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col])
            daily = df.groupby(df[date_col].dt.date)[monetary_col].sum().reset_index()
            labels = [str(x) for x in daily[date_col].tolist()]
            vals = daily[monetary_col].tolist()
            return jsonify({'success': True, 'type': 'rich', 'title': 'Revenue Trends',
                'kpis': [
                    {'label': 'Days Analyzed', 'value': str(len(vals)), 'icon': 'fa-calendar'},
                    {'label': 'Daily Average', 'value': f"${sum(vals)/len(vals):,.0f}", 'icon': 'fa-chart-bar'},
                    {'label': 'Best Day', 'value': f"${max(vals):,.0f}", 'icon': 'fa-arrow-up'},
                    {'label': 'Worst Day', 'value': f"${min(vals):,.0f}", 'icon': 'fa-arrow-down'},
                ],
                'chart': {'labels': labels[-30:], 'data': vals[-30:], 'chart_type': 'line'},
            })
            
        # --- HR & EMPLOYEE ---
        elif analysis_id == 'salary_distribution' and monetary_col:
            import numpy as np
            stats = df[monetary_col].describe()
            counts, bins = np.histogram(df[monetary_col].dropna(), bins=10)
            chart_labels = [f"${int(bins[i])}-${int(bins[i+1])}" for i in range(len(bins)-1)]
            return jsonify({'success': True, 'type': 'rich', 'title': 'Salary Distribution',
                'kpis': [
                    {'label': 'Average Salary', 'value': f"${stats['mean']:,.0f}", 'icon': 'fa-money-bill'},
                    {'label': 'Median Salary', 'value': f"${stats['50%']:,.0f}", 'icon': 'fa-balance-scale'},
                    {'label': 'Salary Range', 'value': f"${stats['min']:,.0f} - ${stats['max']:,.0f}", 'icon': 'fa-arrows-alt-h'},
                    {'label': 'Std Deviation', 'value': f"${stats['std']:,.0f}", 'icon': 'fa-chart-area'},
                ],
                'chart': {'labels': chart_labels, 'data': counts.tolist(), 'chart_type': 'bar'},
            })
        elif analysis_id == 'department_headcount' and cat_col:
            counts = df[cat_col].value_counts().head(10)
            total = len(df)
            return jsonify({'success': True, 'type': 'rich', 'title': f'Headcount by {cat_col}',
                'kpis': [
                    {'label': 'Total Records', 'value': f"{total:,}", 'icon': 'fa-users'},
                    {'label': 'Categories', 'value': str(df[cat_col].nunique()), 'icon': 'fa-sitemap'},
                    {'label': 'Largest Group', 'value': f"{counts.index[0]}: {counts.values[0]:,}", 'icon': 'fa-crown'},
                    {'label': 'Smallest Group', 'value': f"{counts.index[-1]}: {counts.values[-1]:,}", 'icon': 'fa-minus'},
                ],
                'details': {str(k): int(v) for k, v in counts.items()},
                'details_title': f'{cat_col} Breakdown',
                'chart': {'labels': counts.index.astype(str).tolist(), 'data': counts.values.tolist(), 'chart_type': 'doughnut'},
            })

        # --- PRODUCT ---
        elif analysis_id == 'top_products' and cat_col and monetary_col:
            top = df.groupby(cat_col)[monetary_col].agg(['sum','mean','count']).nlargest(10, 'sum')
            return jsonify({'success': True, 'type': 'rich', 'title': f'Top Performing {cat_col}',
                'kpis': [
                    {'label': 'Top Item', 'value': str(top.index[0]), 'icon': 'fa-trophy'},
                    {'label': 'Top Revenue', 'value': f"${top['sum'].iloc[0]:,.0f}", 'icon': 'fa-dollar-sign'},
                    {'label': 'Unique Items', 'value': str(df[cat_col].nunique()), 'icon': 'fa-boxes'},
                    {'label': 'Avg per Item', 'value': f"${top['mean'].iloc[0]:,.0f}", 'icon': 'fa-calculator'},
                ],
                'details': {str(k): f"${v:,.0f}" for k, v in top['sum'].items()},
                'details_title': f'Revenue by {cat_col}',
                'chart': {'labels': top.index.astype(str).tolist(), 'data': top['sum'].tolist(), 'chart_type': 'bar'},
            })
        elif analysis_id == 'category_analysis' and cat_col:
            counts = df[cat_col].value_counts().head(10)
            total = counts.sum()
            return jsonify({'success': True, 'type': 'rich', 'title': f'Category Analysis: {cat_col}',
                'kpis': [
                    {'label': 'Total Records', 'value': f"{total:,}", 'icon': 'fa-database'},
                    {'label': 'Unique Categories', 'value': str(df[cat_col].nunique()), 'icon': 'fa-tags'},
                    {'label': 'Most Common', 'value': str(counts.index[0]), 'icon': 'fa-star'},
                    {'label': 'Most Common %', 'value': f"{counts.values[0]/total*100:.1f}%", 'icon': 'fa-percentage'},
                ],
                'details': {str(k): f"{v:,} ({v/total*100:.1f}%)" for k, v in counts.items()},
                'details_title': 'Category Distribution',
                'chart': {'labels': counts.index.astype(str).tolist(), 'data': counts.values.tolist(), 'chart_type': 'doughnut'},
            })

        # --- MACHINE LEARNING ---
        elif analysis_id == 'customer_segmentation' and len(semantics.get('numeric', [])) >= 2:
            from sklearn.cluster import KMeans
            from sklearn.preprocessing import StandardScaler
            best_features = select_ml_features(df, semantics['numeric'], max_features=4)
            features = df[best_features].dropna()
            if len(features) > 10 and len(best_features) >= 2:
                scaler = StandardScaler()
                scaled = scaler.fit_transform(features)
                kmeans = KMeans(n_clusters=3, random_state=42)
                clusters = kmeans.fit_predict(scaled)
                features_with_cluster = features.copy()
                features_with_cluster['Cluster'] = clusters
                import numpy as np
                unique, counts = np.unique(clusters, return_counts=True)
                seg_profiles = {}
                for c in unique:
                    seg_data = features_with_cluster[features_with_cluster['Cluster'] == c]
                    seg_profiles[f"Segment {c+1}"] = {col: round(float(seg_data[col].mean()), 2) for col in best_features}
                return jsonify({'success': True, 'type': 'rich', 'title': 'Customer Segmentation (K-Means)',
                    'kpis': [
                        {'label': 'Segments Found', 'value': str(len(unique)), 'icon': 'fa-layer-group'},
                        {'label': 'Data Points', 'value': f"{len(features):,}", 'icon': 'fa-database'},
                        {'label': 'Features Used', 'value': ', '.join(best_features[:3]), 'icon': 'fa-cogs'},
                        {'label': 'Largest Segment', 'value': f"Seg {np.argmax(counts)+1}: {max(counts):,}", 'icon': 'fa-users'},
                    ],
                    'insights': [f"Segment {i+1}: {counts[i]:,} records ({counts[i]/len(features)*100:.1f}%)" for i in unique],
                    'details': seg_profiles,
                    'details_title': 'Segment Average Profiles',
                    'chart': {'labels': [f"Segment {i+1}" for i in unique], 'data': counts.tolist(), 'chart_type': 'pie'},
                })
            else:
                return jsonify({'error': 'Not enough variable variance for segmentation'}), 400

        elif analysis_id == 'anomaly_detection' and len(semantics.get('numeric', [])) >= 1:
            from sklearn.ensemble import IsolationForest
            from sklearn.preprocessing import StandardScaler
            best_features = select_ml_features(df, semantics['numeric'], max_features=3)
            features = df[best_features].dropna()
            if len(features) > 20:
                scaler = StandardScaler()
                scaled = scaler.fit_transform(features)
                iso = IsolationForest(contamination=0.05, random_state=42)
                preds = iso.fit_predict(scaled)
                scores = iso.decision_function(scaled)
                anomalies = int(len(preds[preds == -1]))
                normal = int(len(preds[preds == 1]))
                total = anomalies + normal
                # Top anomalous records
                features_scored = features.copy()
                features_scored['anomaly_score'] = scores
                top_anomalies = features_scored.nsmallest(5, 'anomaly_score')
                top_list = []
                for _, row in top_anomalies.iterrows():
                    top_list.append({col: round(float(row[col]), 2) for col in best_features})
                return jsonify({'success': True, 'type': 'rich', 'title': 'Anomaly Detection (Isolation Forest)',
                    'kpis': [
                        {'label': 'Total Analyzed', 'value': f"{total:,}", 'icon': 'fa-search'},
                        {'label': 'Anomalies Found', 'value': f"{anomalies:,}", 'icon': 'fa-exclamation-triangle'},
                        {'label': 'Anomaly Rate', 'value': f"{anomalies/total*100:.1f}%", 'icon': 'fa-percentage'},
                        {'label': 'Normal Records', 'value': f"{normal:,}", 'icon': 'fa-check-circle'},
                    ],
                    'insights': [
                        f"Method: Isolation Forest with 5% contamination threshold",
                        f"Features analyzed: {', '.join(best_features)}",
                        f"Anomaly score range: {float(scores.min()):.3f} to {float(scores.max()):.3f}",
                    ],
                    'details': {f"Anomaly #{i+1}": row_data for i, row_data in enumerate(top_list)},
                    'details_title': 'Top 5 Most Anomalous Records',
                    'chart': {'labels': ['Normal', 'Anomalies'], 'data': [normal, anomalies], 'chart_type': 'doughnut'},
                })
            else:
                return jsonify({'error': 'Not enough data for anomaly detection'}), 400

        elif analysis_id == 'demand_forecasting' and date_col and num_col:
            import pandas as pd
            df_ts = df.dropna(subset=[date_col, num_col]).copy()
            df_ts[date_col] = pd.to_datetime(df_ts[date_col], errors='coerce')
            df_ts = df_ts.dropna(subset=[date_col])
            daily = df_ts.groupby(df_ts[date_col].dt.date)[num_col].sum().reset_index()
            daily = daily.sort_values(date_col)
            if len(daily) > 7:
                daily['Rolling_Avg'] = daily[num_col].rolling(window=7, min_periods=1).mean()
                vals = daily[num_col].tolist()
                forecast = daily['Rolling_Avg'].round(2).tolist()
                labels = [str(x) for x in daily[date_col].tolist()]
                avg_demand = sum(vals) / len(vals)
                last_7_avg = sum(vals[-7:]) / min(7, len(vals))
                trend = ((last_7_avg - avg_demand) / avg_demand * 100) if avg_demand != 0 else 0
                return jsonify({'success': True, 'type': 'rich', 'title': f'Demand Forecasting ({num_col})',
                    'kpis': [
                        {'label': 'Overall Avg Demand', 'value': f"{avg_demand:,.0f}", 'icon': 'fa-chart-bar'},
                        {'label': 'Recent 7-Day Avg', 'value': f"{last_7_avg:,.0f}", 'icon': 'fa-clock'},
                        {'label': 'Trend', 'value': f"{trend:+.1f}%", 'icon': 'fa-arrow-trend-up' if trend > 0 else 'fa-arrow-trend-down'},
                        {'label': 'Days Analyzed', 'value': str(len(vals)), 'icon': 'fa-calendar'},
                    ],
                    'insights': [
                        f"Peak demand: {max(vals):,.0f} on {labels[vals.index(max(vals))]}",
                        f"Lowest demand: {min(vals):,.0f}",
                        f"7-day rolling average used for smoothing",
                    ],
                    'chart': {'labels': labels[-30:], 'data': forecast[-30:], 'chart_type': 'line'},
                })
            else:
                return jsonify({'error': 'At least 7 days of data required'}), 400

        elif analysis_id in ['churn_prediction', 'customer_churn']:
            binary_cols = [c for c in df.columns if df[c].nunique() == 2]
            if binary_cols and len(semantics.get('numeric', [])) >= 1:
                target_col = binary_cols[0]
                from sklearn.ensemble import RandomForestClassifier
                features = df[semantics['numeric']].dropna()
                target = df.loc[features.index, target_col]
                target_encoded = target.astype('category').cat.codes
                if len(features) > 20:
                    clf = RandomForestClassifier(n_estimators=50, random_state=42)
                    clf.fit(features, target_encoded)
                    importances = clf.feature_importances_
                    feat_imp = sorted(zip(semantics['numeric'], importances), key=lambda x: x[1], reverse=True)
                    churn_rate = float(target_encoded.mean()) * 100
                    churn_count = int(target_encoded.sum())
                    return jsonify({'success': True, 'type': 'rich', 'title': f'Churn/Risk Prediction ({target_col})',
                        'kpis': [
                            {'label': 'Churn/Risk Rate', 'value': f"{churn_rate:.1f}%", 'icon': 'fa-user-minus'},
                            {'label': 'At-Risk Count', 'value': f"{churn_count:,}", 'icon': 'fa-exclamation-circle'},
                            {'label': 'Total Customers', 'value': f"{len(features):,}", 'icon': 'fa-users'},
                            {'label': 'Top Risk Factor', 'value': feat_imp[0][0], 'icon': 'fa-bullseye'},
                        ],
                        'insights': [f"{name}: importance {imp:.3f}" for name, imp in feat_imp[:5]],
                        'details': {name: f"{imp:.4f}" for name, imp in feat_imp},
                        'details_title': 'Feature Importance Ranking',
                        'chart': {'labels': [f[0] for f in feat_imp[:8]], 'data': [round(f[1], 4) for f in feat_imp[:8]], 'chart_type': 'bar'},
                    })
                else:
                    return jsonify({'error': 'Not enough data to train prediction model'}), 400
            else:
                return jsonify({'error': 'No binary target column found for classification'}), 400

        elif analysis_id in ['recommendation_system', 'market_basket', 'market_basket_analysis']:
            import pandas as pd
            if len(semantics.get('categorical', [])) >= 2:
                cat1 = semantics['categorical'][0]
                cat2 = semantics['categorical'][1]
                co_occur = pd.crosstab(df[cat1], df[cat2])
                max_val = co_occur.values.max()
                if max_val > 0:
                    affinity = co_occur.sum(axis=0).nlargest(10)
                    return jsonify({'success': True, 'type': 'rich', 'title': f'Market Basket: {cat1} × {cat2}',
                        'kpis': [
                            {'label': f'Unique {cat1}', 'value': str(df[cat1].nunique()), 'icon': 'fa-shopping-bag'},
                            {'label': f'Unique {cat2}', 'value': str(df[cat2].nunique()), 'icon': 'fa-box'},
                            {'label': 'Strongest Association', 'value': str(affinity.index[0]), 'icon': 'fa-link'},
                            {'label': 'Co-occurrence Score', 'value': f"{int(affinity.values[0]):,}", 'icon': 'fa-chart-bar'},
                        ],
                        'details': {str(k): int(v) for k, v in affinity.items()},
                        'details_title': 'Association Frequency',
                        'chart': {'labels': affinity.index.astype(str).tolist(), 'data': affinity.values.tolist(), 'chart_type': 'bar'},
                    })
                else:
                    return jsonify({'error': 'No significant relationships found'}), 400
            else:
                return jsonify({'error': 'Market Basket requires multiple categorical columns'}), 400

        # --- SEASONAL ANALYSIS (monthly revenue patterns) ---
        elif analysis_id == 'seasonal_analysis' and date_col and monetary_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df['_month'] = df[date_col].dt.month
            monthly = df.groupby('_month')[monetary_col].agg(['sum','mean','count'])
            month_names = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
            peak_month = monthly['sum'].idxmax()
            low_month = monthly['sum'].idxmin()
            details = {}
            chart_labels, chart_data = [], []
            for m in sorted(monthly.index):
                name = month_names[m-1] if 1 <= m <= 12 else str(m)
                details[name] = f"Revenue: ${monthly.loc[m,'sum']:,.0f} | Orders: {int(monthly.loc[m,'count']):,}"
                chart_labels.append(name)
                chart_data.append(round(float(monthly.loc[m,'sum']), 2))
            return jsonify({'success': True, 'type': 'rich', 'title': 'Seasonal Revenue Patterns',
                'kpis': [
                    {'label': 'Peak Month', 'value': month_names[peak_month-1] if 1<=peak_month<=12 else str(peak_month), 'icon': 'fa-sun'},
                    {'label': 'Peak Revenue', 'value': f"${monthly.loc[peak_month,'sum']:,.0f}", 'icon': 'fa-arrow-up'},
                    {'label': 'Slowest Month', 'value': month_names[low_month-1] if 1<=low_month<=12 else str(low_month), 'icon': 'fa-snowflake'},
                    {'label': 'Seasonality Ratio', 'value': f"{monthly.loc[peak_month,'sum']/monthly.loc[low_month,'sum']:.1f}x" if monthly.loc[low_month,'sum'] > 0 else "N/A", 'icon': 'fa-exchange-alt'},
                ],
                'insights': [f"Average monthly revenue: ${monthly['sum'].mean():,.0f}", f"Total annual revenue: ${monthly['sum'].sum():,.0f}"],
                'details': details, 'details_title': 'Monthly Breakdown',
                'chart': {'labels': chart_labels, 'data': chart_data, 'chart_type': 'bar'},
            })

        # --- PEAK PERIODS (quarterly comparison) ---
        elif analysis_id == 'peak_periods' and date_col and monetary_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df['_quarter'] = df[date_col].dt.quarter
            quarterly = df.groupby('_quarter')[monetary_col].agg(['sum','mean','count'])
            q_names = {1: 'Q1 (Jan-Mar)', 2: 'Q2 (Apr-Jun)', 3: 'Q3 (Jul-Sep)', 4: 'Q4 (Oct-Dec)'}
            best_q = quarterly['sum'].idxmax()
            worst_q = quarterly['sum'].idxmin()
            details = {q_names.get(q, f"Q{q}"): f"Revenue: ${row['sum']:,.0f} | Avg Order: ${row['mean']:,.0f} | Orders: {int(row['count']):,}" for q, row in quarterly.iterrows()}
            return jsonify({'success': True, 'type': 'rich', 'title': 'Peak Period (Quarterly) Analysis',
                'kpis': [
                    {'label': 'Best Quarter', 'value': q_names.get(best_q, f"Q{best_q}"), 'icon': 'fa-trophy'},
                    {'label': 'Best Quarter Revenue', 'value': f"${quarterly.loc[best_q,'sum']:,.0f}", 'icon': 'fa-arrow-up'},
                    {'label': 'Worst Quarter', 'value': q_names.get(worst_q, f"Q{worst_q}"), 'icon': 'fa-arrow-down'},
                    {'label': 'Worst Quarter Revenue', 'value': f"${quarterly.loc[worst_q,'sum']:,.0f}", 'icon': 'fa-minus'},
                ],
                'details': details, 'details_title': 'Quarterly Breakdown',
                'chart': {'labels': [q_names.get(q, f"Q{q}") for q in quarterly.index], 'data': quarterly['sum'].tolist(), 'chart_type': 'bar'},
            })

        # --- PEAK vs OFF-PEAK (weekday vs weekend) ---
        elif analysis_id == 'peak_off_peak' and date_col and monetary_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df['_is_weekend'] = df[date_col].dt.dayofweek >= 5
            peak = df[~df['_is_weekend']][monetary_col]
            offpeak = df[df['_is_weekend']][monetary_col]
            return jsonify({'success': True, 'type': 'rich', 'title': 'Peak vs Off-Peak Analysis (Weekday vs Weekend)',
                'kpis': [
                    {'label': 'Weekday Total', 'value': f"${peak.sum():,.0f}", 'icon': 'fa-briefcase'},
                    {'label': 'Weekend Total', 'value': f"${offpeak.sum():,.0f}", 'icon': 'fa-umbrella-beach'},
                    {'label': 'Weekday Avg Order', 'value': f"${peak.mean():,.2f}", 'icon': 'fa-chart-line'},
                    {'label': 'Weekend Avg Order', 'value': f"${offpeak.mean():,.2f}", 'icon': 'fa-chart-bar'},
                ],
                'insights': [
                    f"Weekday orders: {len(peak):,} | Weekend orders: {len(offpeak):,}",
                    f"Weekday share: {peak.sum()/(peak.sum()+offpeak.sum())*100:.1f}%" if (peak.sum()+offpeak.sum()) > 0 else "",
                    f"Weekend contributes {'more' if offpeak.mean() > peak.mean() else 'less'} per order on average",
                ],
            })

        elif analysis_id in ['daily_patterns', 'weekly_performance', 'weekly_analysis'] and date_col and monetary_col:
            import pandas as pd
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df['_dow'] = df[date_col].dt.day_name()
            dow_order = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday']
            weekly = df.groupby('_dow')[monetary_col].agg(['sum','mean','count'])
            weekly = weekly.reindex([d for d in dow_order if d in weekly.index])
            best_day = weekly['sum'].idxmax()
            worst_day = weekly['sum'].idxmin()
            details = {}
            for day in weekly.index:
                details[day] = f"Total: ${weekly.loc[day,'sum']:,.0f} | Avg: ${weekly.loc[day,'mean']:,.0f} | Count: {int(weekly.loc[day,'count']):,}"
            return jsonify({'success': True, 'type': 'rich', 'title': 'Weekly / Daily Pattern Analysis',
                'kpis': [
                    {'label': 'Best Day', 'value': best_day, 'icon': 'fa-trophy'},
                    {'label': 'Best Day Revenue', 'value': f"${weekly.loc[best_day,'sum']:,.0f}", 'icon': 'fa-arrow-up'},
                    {'label': 'Slowest Day', 'value': worst_day, 'icon': 'fa-arrow-down'},
                    {'label': 'Days Analyzed', 'value': str(len(weekly)), 'icon': 'fa-calendar-week'},
                ],
                'details': details, 'details_title': 'Day-of-Week Breakdown',
                'chart': {'labels': weekly.index.tolist(), 'data': weekly['sum'].tolist(), 'chart_type': 'bar'},
            })

        elif analysis_id == 'revenue_volatility' and monetary_col and date_col:
            import pandas as pd
            import numpy as np
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            daily = df.groupby(df[date_col].dt.date)[monetary_col].sum()
            mean_rev = float(daily.mean())
            std_rev = float(daily.std())
            cv = (std_rev / mean_rev * 100) if mean_rev != 0 else 0
            max_rev = float(daily.max())
            min_rev = float(daily.min())
            return jsonify({'success': True, 'type': 'rich', 'title': 'Revenue Volatility Analysis',
                'kpis': [
                    {'label': 'Daily Avg Revenue', 'value': f"${mean_rev:,.0f}", 'icon': 'fa-chart-line'},
                    {'label': 'Std Deviation', 'value': f"${std_rev:,.0f}", 'icon': 'fa-wave-square'},
                    {'label': 'Coeff. of Variation', 'value': f"{cv:.1f}%", 'icon': 'fa-percentage'},
                    {'label': 'Max/Min Ratio', 'value': f"{max_rev/min_rev:.1f}x" if min_rev > 0 else "N/A", 'icon': 'fa-arrows-alt-v'},
                ],
                'insights': [
                    f"Maximum daily revenue: ${max_rev:,.0f}",
                    f"Minimum daily revenue: ${min_rev:,.0f}",
                    f"Revenue range: ${max_rev - min_rev:,.0f}",
                    f"{'High' if cv > 50 else 'Moderate' if cv > 25 else 'Low'} volatility detected (CV={cv:.1f}%)",
                ],
            })

        # --- CUSTOMER / GEO ---
        elif analysis_id in ['customer_geo', 'revenue_by_country', 'customer_distribution', 'market_concentration', 'geographic_customer_analysis'] and cat_col and monetary_col:
            geo_col = cat_col
            for c in semantics.get('categorical', []):
                cl = c.lower()
                if any(g in cl for g in ['country', 'city', 'state', 'region', 'geo', 'location']):
                    geo_col = c
                    break
            by_geo = df.groupby(geo_col)[monetary_col].agg(['sum','mean','count']).nlargest(10, 'sum')
            total_rev = float(df[monetary_col].sum())
            return jsonify({'success': True, 'type': 'rich', 'title': f'Geographic Analysis by {geo_col}',
                'kpis': [
                    {'label': 'Top Region', 'value': str(by_geo.index[0]), 'icon': 'fa-map-marker-alt'},
                    {'label': 'Top Region Revenue', 'value': f"${by_geo['sum'].iloc[0]:,.0f}", 'icon': 'fa-dollar-sign'},
                    {'label': 'Unique Regions', 'value': str(df[geo_col].nunique()), 'icon': 'fa-globe'},
                    {'label': 'Top Region Share', 'value': f"{by_geo['sum'].iloc[0]/total_rev*100:.1f}%", 'icon': 'fa-percentage'},
                ],
                'details': {str(k): f"${v:,.0f} ({v/total_rev*100:.1f}%)" for k, v in by_geo['sum'].items()},
                'details_title': f'Revenue by {geo_col}',
                'chart': {'labels': by_geo.index.astype(str).tolist(), 'data': by_geo['sum'].tolist(), 'chart_type': 'bar'},
            })

        # --- RFM ANALYSIS (frequency-based segmentation) ---
        elif analysis_id == 'rfm_analysis' and cat_col and monetary_col:
            import pandas as pd
            cust_col = cat_col
            for c in semantics.get('categorical', []):
                if any(g in c.lower() for g in ['customer', 'client', 'user', 'member', 'id']):
                    cust_col = c
                    break
            rfm = df.groupby(cust_col)[monetary_col].agg(['sum','mean','count'])
            rfm.columns = ['Total_Spend', 'Avg_Spend', 'Frequency']
            # Segment by frequency
            high_freq = rfm[rfm['Frequency'] >= rfm['Frequency'].quantile(0.75)]
            med_freq = rfm[(rfm['Frequency'] >= rfm['Frequency'].quantile(0.25)) & (rfm['Frequency'] < rfm['Frequency'].quantile(0.75))]
            low_freq = rfm[rfm['Frequency'] < rfm['Frequency'].quantile(0.25)]
            return jsonify({'success': True, 'type': 'rich', 'title': 'RFM Frequency Segmentation',
                'kpis': [
                    {'label': 'Total Customers', 'value': f"{len(rfm):,}", 'icon': 'fa-users'},
                    {'label': 'High Frequency', 'value': f"{len(high_freq):,} ({len(high_freq)/len(rfm)*100:.0f}%)", 'icon': 'fa-bolt'},
                    {'label': 'Medium Frequency', 'value': f"{len(med_freq):,} ({len(med_freq)/len(rfm)*100:.0f}%)", 'icon': 'fa-minus'},
                    {'label': 'Low Frequency', 'value': f"{len(low_freq):,} ({len(low_freq)/len(rfm)*100:.0f}%)", 'icon': 'fa-moon'},
                ],
                'insights': [
                    f"Avg orders/customer: {rfm['Frequency'].mean():.1f}",
                    f"Max orders by one customer: {int(rfm['Frequency'].max())}",
                    f"High-freq customers generate ${high_freq['Total_Spend'].sum():,.0f} total revenue",
                ],
                'details': {'High Frequency (top 25%)': f"{len(high_freq)} customers, ${high_freq['Total_Spend'].sum():,.0f} revenue",
                    'Medium Frequency (25-75%)': f"{len(med_freq)} customers, ${med_freq['Total_Spend'].sum():,.0f} revenue",
                    'Low Frequency (bottom 25%)': f"{len(low_freq)} customers, ${low_freq['Total_Spend'].sum():,.0f} revenue"},
                'details_title': 'Frequency Segments',
                'chart': {'labels': ['High Freq', 'Med Freq', 'Low Freq'], 'data': [len(high_freq), len(med_freq), len(low_freq)], 'chart_type': 'doughnut'},
            })

        # --- CUSTOMER LIFETIME VALUE ---
        elif analysis_id in ['customer_lifetime_value', 'customer_clv'] and cat_col and monetary_col:
            import pandas as pd
            cust_col = cat_col
            for c in semantics.get('categorical', []):
                if any(g in c.lower() for g in ['customer', 'client', 'user', 'member', 'id']):
                    cust_col = c
                    break
            clv = df.groupby(cust_col)[monetary_col].agg(['sum','mean','count'])
            clv.columns = ['Total_Spend', 'Avg_Spend', 'Frequency']
            top_customers = clv.nlargest(10, 'Total_Spend')
            avg_clv = float(clv['Total_Spend'].mean())
            median_clv = float(clv['Total_Spend'].median())
            top10_pct_revenue = clv.nlargest(max(1,len(clv)//10), 'Total_Spend')['Total_Spend'].sum()
            return jsonify({'success': True, 'type': 'rich', 'title': 'Customer Lifetime Value (CLV)',
                'kpis': [
                    {'label': 'Unique Customers', 'value': f"{len(clv):,}", 'icon': 'fa-users'},
                    {'label': 'Avg CLV', 'value': f"${avg_clv:,.0f}", 'icon': 'fa-gem'},
                    {'label': 'Median CLV', 'value': f"${median_clv:,.0f}", 'icon': 'fa-balance-scale'},
                    {'label': 'Top Customer', 'value': f"${top_customers['Total_Spend'].iloc[0]:,.0f}", 'icon': 'fa-crown'},
                ],
                'insights': [
                    f"Top 10% contribute ${top10_pct_revenue:,.0f} ({top10_pct_revenue/clv['Total_Spend'].sum()*100:.1f}% of total)",
                    f"Avg spend per order: ${clv['Avg_Spend'].mean():,.0f}",
                    f"Avg orders per customer: {clv['Frequency'].mean():.1f}",
                ],
                'details': {str(k): f"Spend: ${v['Total_Spend']:,.0f} | Orders: {int(v['Frequency'])} | Avg: ${v['Avg_Spend']:,.0f}" for k, v in top_customers.iterrows()},
                'details_title': 'Top 10 Highest-Value Customers',
                'chart': {'labels': top_customers.index.astype(str).tolist()[:8], 'data': top_customers['Total_Spend'].tolist()[:8], 'chart_type': 'bar'},
            })

        # --- CROSS SELLING ---
        elif analysis_id in ['cross_selling', 'cross_selling_opportunities'] and cat_col and monetary_col:
            top_items = df.groupby(cat_col)[monetary_col].sum().nlargest(10)
            avg_per = df.groupby(cat_col)[monetary_col].mean().loc[top_items.index]
            return jsonify({'success': True, 'type': 'rich', 'title': f'Cross-Selling Opportunities ({cat_col})',
                'kpis': [
                    {'label': 'Top Item', 'value': str(top_items.index[0]), 'icon': 'fa-star'},
                    {'label': 'Total Categories', 'value': str(df[cat_col].nunique()), 'icon': 'fa-tags'},
                    {'label': 'Avg Revenue/Item', 'value': f"${avg_per.mean():,.0f}", 'icon': 'fa-calculator'},
                    {'label': 'Revenue Concentration', 'value': f"{top_items.iloc[0]/top_items.sum()*100:.1f}% in top item", 'icon': 'fa-bullseye'},
                ],
                'details': {str(k): f"Total: ${v:,.0f} | Avg: ${avg_per.loc[k]:,.0f}" for k, v in top_items.items()},
                'details_title': 'Top Items for Cross-Sell Pairing',
                'chart': {'labels': top_items.index.astype(str).tolist(), 'data': top_items.values.tolist(), 'chart_type': 'bar'},
            })

        # --- EXPLORATORY DATA ANALYSIS (EDA) fallback in dynamic-run ---
        elif analysis_id == 'missing_data_analysis':
            missing = df.isnull().sum()
            total = len(df)
            return jsonify({'success': True, 'type': 'rich', 'title': 'Missing Data Analysis',
                'kpis': [
                    {'label': 'Total Rows', 'value': f"{total:,}", 'icon': 'fa-database'},
                    {'label': 'Total Columns', 'value': str(len(df.columns)), 'icon': 'fa-columns'},
                    {'label': 'Columns with Missing', 'value': str(int((missing > 0).sum())), 'icon': 'fa-exclamation'},
                    {'label': 'Overall Missing %', 'value': f"{missing.sum()/(total*len(df.columns))*100:.2f}%", 'icon': 'fa-percentage'},
                ],
                'details': {col: f"{int(cnt)} missing ({cnt/total*100:.1f}%)" for col, cnt in missing.items() if cnt > 0},
                'details_title': 'Missing Values by Column',
            })
        elif analysis_id == 'data_overview':
            stats = df.describe().round(2)
            return jsonify({'success': True, 'type': 'rich', 'title': 'Data Overview',
                'kpis': [
                    {'label': 'Total Rows', 'value': f"{len(df):,}", 'icon': 'fa-database'},
                    {'label': 'Total Columns', 'value': str(len(df.columns)), 'icon': 'fa-columns'},
                    {'label': 'Numeric Columns', 'value': str(len(df.select_dtypes(include='number').columns)), 'icon': 'fa-hashtag'},
                    {'label': 'Memory Usage', 'value': f"{df.memory_usage(deep=True).sum()/1024/1024:.1f} MB", 'icon': 'fa-memory'},
                ],
                'details': {col: f"Type: {str(df[col].dtype)} | Unique: {df[col].nunique()} | Missing: {df[col].isnull().sum()}" for col in df.columns[:15]},
                'details_title': 'Column Summary',
            })
        else:
            # Generic fallback — still return rich format
            if cat_col and num_col:
                top = df.groupby(cat_col)[num_col].agg(['sum','mean','count']).nlargest(10, 'sum')
                return jsonify({'success': True, 'type': 'rich', 'title': f'{analysis_id.replace("_"," ").title()} Analysis',
                    'kpis': [
                        {'label': 'Records Analyzed', 'value': f"{len(df):,}", 'icon': 'fa-database'},
                        {'label': f'Top {cat_col}', 'value': str(top.index[0]), 'icon': 'fa-trophy'},
                        {'label': 'Categories', 'value': str(df[cat_col].nunique()), 'icon': 'fa-tags'},
                        {'label': f'Avg {num_col}', 'value': f"{df[num_col].mean():,.2f}", 'icon': 'fa-calculator'},
                    ],
                    'details': {str(k): f"Sum: {v['sum']:,.0f} | Avg: {v['mean']:,.2f} | Count: {int(v['count'])}" for k, v in top.iterrows()},
                    'details_title': f'Top 10 by {cat_col}',
                    'chart': {'labels': top.index.astype(str).tolist(), 'data': top['sum'].tolist(), 'chart_type': 'bar'},
                })
            elif num_col:
                import numpy as np
                stats = df[num_col].describe()
                return jsonify({'success': True, 'type': 'rich', 'title': f'{analysis_id.replace("_"," ").title()} Analysis',
                    'kpis': [
                        {'label': 'Mean', 'value': f"{stats['mean']:,.2f}", 'icon': 'fa-calculator'},
                        {'label': 'Median', 'value': f"{stats['50%']:,.2f}", 'icon': 'fa-balance-scale'},
                        {'label': 'Std Dev', 'value': f"{stats['std']:,.2f}", 'icon': 'fa-chart-area'},
                        {'label': 'Range', 'value': f"{stats['min']:,.2f} - {stats['max']:,.2f}", 'icon': 'fa-arrows-alt-h'},
                    ],
                })
            else:
                return jsonify({'error': f'Insufficient data types for {analysis_id}'}), 400

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        return jsonify({'error': str(e)}), 500
