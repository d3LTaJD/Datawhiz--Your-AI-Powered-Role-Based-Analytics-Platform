"""
Finance & Market Analysis API Routes
Includes portfolio analysis, risk metrics, technical indicators, and financial forecasting
"""

import os
import pandas as pd
import numpy as np
from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Import ML models
try:
    from app.api.ml_models import arima_forecast, prophet_forecast, lstm_forecast
    ML_MODELS_AVAILABLE = True
except ImportError:
    ML_MODELS_AVAILABLE = False
    print("[WARNING] ML models not available")

finance_bp = Blueprint('finance', __name__, url_prefix='/api/finance')


def load_data_file(filepath):
    """Load data file (CSV or Excel)"""
    try:
        if filepath.endswith('.csv'):
            return pd.read_csv(filepath, encoding='utf-8-sig', low_memory=False)
        elif filepath.endswith(('.xlsx', '.xls')):
            return pd.read_csv(filepath, encoding='utf-8-sig', low_memory=False)
        return None
    except Exception as e:
        print(f"Error loading file: {e}")
        return None


def validate_financial_data(df):
    """
    Validate if dataset is suitable for financial time-series analysis.
    
    Returns:
        dict with keys:
            - is_financial: bool
            - has_date_column: bool
            - has_price_column: bool
            - is_survey_data: bool
            - reason: str (explanation)
            - allowed_features: list (which features can be used)
    """
    if df is None or len(df) == 0:
        return {
            'is_financial': False,
            'has_date_column': False,
            'has_price_column': False,
            'is_survey_data': True,
            'reason': 'Dataset is empty or could not be loaded',
            'allowed_features': ['descriptive_stats', 'correlation']
        }
    
    # Check for date/time columns
    date_keywords = ['date', 'time', 'timestamp', 'period', 'datetime']
    date_cols = []
    for col in df.columns:
        col_lower = col.lower()
        if any(kw in col_lower for kw in date_keywords):
            try:
                # Try to parse as datetime
                test_dates = pd.to_datetime(df[col].head(10), errors='coerce')
                if test_dates.notna().sum() >= 5:  # At least 5 valid dates
                    date_cols.append(col)
            except:
                pass
    
    has_date_column = len(date_cols) > 0
    
    # Check for price/value columns
    price_keywords = ['close', 'price', 'value', 'amount', 'adj close', 'adj_close']
    price_cols = []
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    
    for col in df.columns:
        col_lower = col.lower()
        if any(kw in col_lower for kw in price_keywords) and col in numeric_cols:
            price_cols.append(col)
    
    # If no explicit price columns, check numeric columns for price-like values
    if not price_cols and numeric_cols:
        for col in numeric_cols[:5]:  # Check first 5 numeric columns
            col_data = df[col].dropna()
            if len(col_data) > 0:
                data_range = col_data.max() - col_data.min()
                data_mean = abs(col_data.mean())
                # Price-like data should have reasonable range and mean
                # Survey data typically has small ranges (1-7, 1-10) and small means
                if data_range > 50 and data_mean > 20:  # Likely price data
                    price_cols.append(col)
                    break
    
    has_price_column = len(price_cols) > 0
    
    # Detect survey/ranking data
    is_survey_data = False
    survey_indicators = []
    
    # Check for common survey column names
    survey_keywords = ['rank', 'rating', 'preference', 'score', 'age', 'gender', 'survey']
    for col in df.columns:
        col_lower = col.lower()
        if any(kw in col_lower for kw in survey_keywords):
            survey_indicators.append(col)
    
    # Check numeric columns for survey-like patterns
    for col in numeric_cols[:10]:  # Check first 10 numeric columns
        col_data = df[col].dropna()
        if len(col_data) > 0:
            data_range = col_data.max() - col_data.min()
            data_mean = abs(col_data.mean())
            unique_values = col_data.nunique()
            
            # Survey data characteristics:
            # 1. Small range (typically 1-7, 1-10, etc.)
            # 2. Small number of unique values (ratings/ranks)
            # 3. Integer-like values
            # 4. Small mean values
            if (data_range <= 10 and unique_values <= 10 and 
                data_mean < 20 and 
                col_data.dtype in [np.int64, np.int32, 'int64', 'int32']):
                is_survey_data = True
                survey_indicators.append(col)
                break
    
    # Determine if this is financial data
    is_financial = has_date_column and has_price_column and not is_survey_data
    
    # Determine allowed features
    if is_financial:
        allowed_features = [
            'portfolio_analysis', 'risk_analysis', 'technical_indicators',
            'forecast', 'backtest', 'trading_signals', 'portfolio_optimization',
            'garch_volatility', 'performance_attribution', 'asset_allocation',
            'correlation_matrix', 'financial_ratios', 'descriptive_stats'
        ]
        reason = 'Dataset appears to be financial time-series data'
    elif is_survey_data:
        allowed_features = [
            'descriptive_stats', 'correlation_matrix', 'basic_charts'
        ]
        reason = 'Dataset appears to be survey/ranking data, not financial time-series. Advanced financial features require price data with dates.'
    elif not has_date_column:
        allowed_features = [
            'descriptive_stats', 'correlation_matrix', 'basic_charts', 'financial_ratios'
        ]
        reason = 'Dataset lacks date/time column. Financial time-series analysis requires temporal data.'
    elif not has_price_column:
        allowed_features = [
            'descriptive_stats', 'correlation_matrix', 'basic_charts', 'financial_ratios'
        ]
        reason = 'Dataset lacks price/value columns. Financial analysis requires price or return data.'
    else:
        allowed_features = [
            'descriptive_stats', 'correlation_matrix', 'basic_charts'
        ]
        reason = 'Dataset structure does not match financial time-series requirements'
    
    return {
        'is_financial': is_financial,
        'has_date_column': has_date_column,
        'has_price_column': has_price_column,
        'is_survey_data': is_survey_data,
        'date_columns': date_cols,
        'price_columns': price_cols,
        'survey_indicators': survey_indicators[:5],  # Limit to first 5
        'reason': reason,
        'allowed_features': allowed_features
    }


def calculate_portfolio_metrics(prices_df, weights=None):
    """
    Calculate portfolio performance metrics
    
    Args:
        prices_df: DataFrame with asset prices (columns = assets, index = dates)
        weights: Portfolio weights (if None, equal weights)
    
    Returns:
        Dictionary with portfolio metrics
    """
    try:
        # Calculate returns
        returns = prices_df.pct_change().dropna()
        
        # Portfolio weights
        if weights is None:
            weights = np.array([1/len(returns.columns)] * len(returns.columns))
        else:
            weights = np.array(weights)
            weights = weights / weights.sum()  # Normalize
        
        # Portfolio returns
        portfolio_returns = (returns * weights).sum(axis=1)
        
        # Metrics
        total_return = (1 + portfolio_returns).prod() - 1
        annualized_return = (1 + total_return) ** (252 / len(portfolio_returns)) - 1
        volatility = portfolio_returns.std() * np.sqrt(252)
        sharpe_ratio = annualized_return / volatility if volatility > 0 else 0
        
        # Maximum drawdown
        cumulative = (1 + portfolio_returns).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Sortino ratio (downside deviation)
        downside_returns = portfolio_returns[portfolio_returns < 0]
        downside_std = downside_returns.std() * np.sqrt(252) if len(downside_returns) > 0 else 0
        sortino_ratio = annualized_return / downside_std if downside_std > 0 else 0
        
        return {
            'total_return': float(total_return),
            'annualized_return': float(annualized_return),
            'volatility': float(volatility),
            'sharpe_ratio': float(sharpe_ratio),
            'sortino_ratio': float(sortino_ratio),
            'max_drawdown': float(max_drawdown),
            'portfolio_returns': portfolio_returns.tolist(),
            'cumulative_returns': cumulative.tolist(),
            'dates': [str(d) for d in returns.index]
        }
    except Exception as e:
        return {'error': f'Portfolio calculation failed: {str(e)}'}


def calculate_var(returns, confidence_level=0.95):
    """
    Calculate Value at Risk (VaR)
    
    Args:
        returns: Series of returns
        confidence_level: Confidence level (default 0.95)
    
    Returns:
        VaR value
    """
    try:
        var = returns.quantile(1 - confidence_level)
        return float(var)
    except:
        return None


def calculate_cvar(returns, confidence_level=0.95):
    """
    Calculate Conditional Value at Risk (CVaR) / Expected Shortfall
    
    Args:
        returns: Series of returns
        confidence_level: Confidence level (default 0.95)
    
    Returns:
        CVaR value
    """
    try:
        var = returns.quantile(1 - confidence_level)
        cvar = returns[returns <= var].mean()
        return float(cvar)
    except:
        return None


def calculate_beta(asset_returns, market_returns):
    """
    Calculate Beta (market sensitivity)
    
    Args:
        asset_returns: Series of asset returns
        market_returns: Series of market returns
    
    Returns:
        Beta value
    """
    try:
        covariance = np.cov(asset_returns, market_returns)[0][1]
        market_variance = np.var(market_returns)
        beta = covariance / market_variance if market_variance > 0 else 0
        return float(beta)
    except:
        return None


def calculate_technical_indicators(df, price_col='Close', volume_col=None):
    """
    Calculate technical indicators
    
    Args:
        df: DataFrame with OHLCV data
        price_col: Column name for price
        volume_col: Column name for volume (optional)
    
    Returns:
        DataFrame with technical indicators
    """
    try:
        indicators = df.copy()
        
        # Moving averages
        indicators['SMA_20'] = indicators[price_col].rolling(window=20).mean()
        indicators['SMA_50'] = indicators[price_col].rolling(window=50).mean()
        indicators['EMA_12'] = indicators[price_col].ewm(span=12, adjust=False).mean()
        indicators['EMA_26'] = indicators[price_col].ewm(span=26, adjust=False).mean()
        
        # MACD
        indicators['MACD'] = indicators['EMA_12'] - indicators['EMA_26']
        indicators['MACD_Signal'] = indicators['MACD'].ewm(span=9, adjust=False).mean()
        indicators['MACD_Histogram'] = indicators['MACD'] - indicators['MACD_Signal']
        
        # RSI
        delta = indicators[price_col].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        indicators['RSI'] = 100 - (100 / (1 + rs))
        
        # Bollinger Bands
        indicators['BB_Middle'] = indicators[price_col].rolling(window=20).mean()
        bb_std = indicators[price_col].rolling(window=20).std()
        indicators['BB_Upper'] = indicators['BB_Middle'] + (bb_std * 2)
        indicators['BB_Lower'] = indicators['BB_Middle'] - (bb_std * 2)
        
        # Volume indicators (if available)
        if volume_col and volume_col in df.columns:
            indicators['Volume_SMA'] = indicators[volume_col].rolling(window=20).mean()
            indicators['Volume_Ratio'] = indicators[volume_col] / indicators['Volume_SMA']
        
        return indicators
    except Exception as e:
        print(f"Error calculating technical indicators: {e}")
        return df


def check_feature_allowed(validation_result, feature_name):
    """
    Check if a feature is allowed based on data validation.
    
    Returns:
        tuple: (is_allowed: bool, error_message: str or None)
    """
    if validation_result['is_financial']:
        return True, None
    
    if feature_name in validation_result['allowed_features']:
        return True, None
    
    # Block advanced financial features for non-financial data
    blocked_features = {
        'portfolio_analysis': 'Portfolio analysis requires financial time-series data with prices and dates.',
        'risk_analysis': 'Risk analysis (VaR, CVaR) requires financial return data.',
        'technical_indicators': 'Technical indicators require price time-series data.',
        'forecast': 'Forecasting requires financial time-series data with dates and prices.',
        'backtest': 'Backtesting requires historical price data.',
        'trading_signals': 'Trading signals require price time-series data.',
        'portfolio_optimization': 'Portfolio optimization requires asset return data.',
        'garch_volatility': 'GARCH volatility requires financial return time-series.',
        'performance_attribution': 'Performance attribution requires portfolio return data.',
        'asset_allocation': 'Asset allocation requires financial asset data.'
    }
    
    error_msg = blocked_features.get(feature_name, 
        f'This feature is not available for this dataset type. {validation_result["reason"]}')
    
    return False, error_msg


@finance_bp.route('/validate-data', methods=['POST'])
def validate_data():
    """Validate if dataset is suitable for financial analysis"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        validation = validate_financial_data(df)
        
        return jsonify({
            'success': True,
            'validation': validation
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Validation failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/quality-check', methods=['POST'])
def finance_quality_check():
    """Check data quality for finance analysis"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Basic quality checks
        total_rows = len(df)
        total_cols = len(df.columns)
        missing_values = df.isnull().sum().to_dict()
        duplicate_rows = int(df.duplicated().sum())
        
        # Identify potential financial columns
        financial_keywords = ['price', 'value', 'amount', 'cost', 'revenue', 'profit', 'loss', 'balance', 'volume', 'marketcap']
        potential_financial_cols = [col for col in df.columns if any(kw in col.lower() for kw in financial_keywords)]
        
        # Identify potential date columns
        date_keywords = ['date', 'time', 'period', 'timestamp']
        potential_date_cols = [col for col in df.columns if any(kw in col.lower() for kw in date_keywords)]
        
        return jsonify({
            'success': True,
            'total_rows': total_rows,
            'total_columns': total_cols,
            'missing_values': missing_values,
            'duplicate_rows': duplicate_rows,
            'potential_financial_columns': potential_financial_cols,
            'potential_date_columns': potential_date_cols,
            'message': 'Quality check completed for finance data.'
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Quality check failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/clean-data', methods=['POST'])
def finance_clean_data():
    """Clean finance data"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        cleaning_options = data.get('options', {}) or data.get('cleaning_options', {})
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        original_rows = len(df)
        missing_values_before = int(df.isnull().sum().sum())
        duplicate_rows_before = int(df.duplicated().sum())
        
        # Remove duplicates if requested
        rows_before_dup = len(df)
        if cleaning_options.get('remove_duplicates', False):
            df = df.drop_duplicates()
            duplicates_removed = rows_before_dup - len(df)
        else:
            duplicates_removed = 0
        
        # Handle missing values
        missing_values_after_cleaning = 0
        if cleaning_options.get('handle_missing') == 'drop':
            df = df.dropna()
            missing_values_removed = missing_values_before
        elif cleaning_options.get('handle_missing') == 'fill':
            fill_method = cleaning_options.get('fill_method', 'mean')
            if fill_method == 'mean':
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                for col in numeric_cols:
                    if df[col].isnull().any():
                        df[col] = df[col].fillna(df[col].mean())
            elif fill_method == 'median':
                numeric_cols = df.select_dtypes(include=[np.number]).columns
                for col in numeric_cols:
                    if df[col].isnull().any():
                        df[col] = df[col].fillna(df[col].median())
            elif fill_method == 'forward':
                df = df.ffill()
            elif fill_method == 'backward':
                df = df.bfill()
            missing_values_after_cleaning = int(df.isnull().sum().sum())
            missing_values_removed = missing_values_before - missing_values_after_cleaning
        else:
            missing_values_removed = 0
        
        # Save cleaned data
        timestamp = int(datetime.now().timestamp())
        cleaned_filename = f"cleaned_{timestamp}.csv"
        cleaned_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], cleaned_filename)
        
        os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
        df.to_csv(cleaned_filepath, index=False, encoding='utf-8-sig', lineterminator='\n')
        
        # Verify file was saved
        if not os.path.exists(cleaned_filepath):
            return jsonify({'error': 'Failed to save cleaned file'}), 500
        
        print(f"[FINANCE CLEAN] Original file: {filename}")
        print(f"[FINANCE CLEAN] Cleaned file saved: {cleaned_filename}")
        print(f"[FINANCE CLEAN] Rows: {original_rows} -> {len(df)}")
        print(f"[FINANCE CLEAN] Duplicates removed: {duplicates_removed}")
        print(f"[FINANCE CLEAN] Missing values filled: {missing_values_removed}")
        
        return jsonify({
            'success': True,
            'cleaned_file': cleaned_filename,
            'original_rows': original_rows,
            'cleaned_rows': len(df),
            'missing_values_before': missing_values_before,
            'missing_values_after': missing_values_after_cleaning,
            'missing_values_removed': missing_values_removed,
            'duplicates_removed': duplicates_removed,
            'message': 'Finance data cleaned successfully.'
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Data cleaning failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/transform-data', methods=['POST'])
def finance_transform_data():
    """Transform finance data"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        transform_options = data.get('options', {}) or data.get('transform_options', {})
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        original_columns = df.columns.tolist()
        date_features_count = 0
        categories_encoded_count = 0
        
        # Handle date column transformation
        if transform_options.get('date_column'):
            date_col = transform_options['date_column']
            if date_col in df.columns:
                df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
                df = df.dropna(subset=[date_col])
                
                # Extract time-based features
                df['Year'] = df[date_col].dt.year
                df['Month'] = df[date_col].dt.month
                df['Day'] = df[date_col].dt.day
                df['DayOfWeek'] = df[date_col].dt.dayofweek
                df['WeekOfYear'] = df[date_col].dt.isocalendar().week.astype(int)
                date_features_count = 5
        
        # Handle categorical encoding
        if transform_options.get('categorical_columns'):
            for col in transform_options['categorical_columns']:
                if col in df.columns and df[col].dtype == 'object':
                    df = pd.get_dummies(df, columns=[col], prefix=col, drop_first=True)
                    categories_encoded_count += 1
        
        # Handle missing values
        if transform_options.get('handle_missing', False):
            for col in df.select_dtypes(include=np.number).columns:
                if df[col].isnull().any():
                    df[col] = df[col].fillna(df[col].median())
        
        # Save transformed data
        timestamp = int(datetime.now().timestamp())
        transformed_filename = f"transformed_finance_{timestamp}.csv"
        transformed_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], transformed_filename)
        
        os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
        df.to_csv(transformed_filepath, index=False, encoding='utf-8-sig', lineterminator='\n')
        
        return jsonify({
            'success': True,
            'transformed_file': transformed_filename,
            'new_columns': [col for col in df.columns if col not in original_columns],
            'total_columns': len(df.columns),
            'date_features_count': date_features_count,
            'categories_encoded_count': categories_encoded_count,
            'message': 'Finance data transformed successfully.'
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Data transformation failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/portfolio-analysis', methods=['POST'])
def portfolio_analysis():
    """Analyze portfolio performance"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        print(f"[FINANCE PORTFOLIO] Loading file: {filename}")
        print(f"[FINANCE PORTFOLIO] File path: {filepath}")
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'portfolio_analysis')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation,
                'suggestion': 'This dataset appears to be survey/ranking data. For financial analysis, please upload data with date columns and price/return columns (e.g., Date, Close, Price, Volume).'
            }), 400
        
        print(f"[FINANCE PORTFOLIO] Data loaded - Shape: {df.shape}")
        print(f"[FINANCE PORTFOLIO] Missing values: {df.isnull().sum().sum()}")
        print(f"[FINANCE PORTFOLIO] Duplicates: {df.duplicated().sum()}")
        
        # Try to detect numeric columns that could represent prices/values
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Also try to detect columns with numeric-like strings (percentages, etc.)
        for col in df.columns:
            if col not in numeric_cols:
                try:
                    # Try to convert to numeric, handling percentages
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        # Remove % signs and convert
                        test_values = sample.astype(str).str.replace('%', '').str.replace(',', '')
                        numeric_test = pd.to_numeric(test_values, errors='coerce')
                        if numeric_test.notna().sum() / len(numeric_test) > 0.7:  # 70% success rate
                            df[col] = pd.to_numeric(test_values, errors='coerce')
                            if col not in numeric_cols:
                                numeric_cols.append(col)
                except:
                    continue
        
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found for portfolio analysis. Please ensure your data contains numeric values (prices, amounts, percentages, etc.)'}), 400
        
        # Use first few numeric columns as "assets" if no explicit price columns found
        price_cols = numeric_cols[:min(5, len(numeric_cols))]
        
        # Try to detect date column
        date_col = None
        for col in df.columns:
            col_lower = col.lower()
            if 'date' in col_lower or 'time' in col_lower:
                try:
                    pd.to_datetime(df[col].head(10), errors='raise')
                    date_col = col
                    break
                except:
                    continue
        
        # If no date column, create a sequential index
        if date_col:
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df = df.sort_values(date_col)
            prices_df = df.set_index(date_col)[price_cols]
        else:
            # Use row index as "time" if no date column
            prices_df = df[price_cols].copy()
            prices_df.index = pd.date_range(start='2020-01-01', periods=len(prices_df), freq='D')
        
        # Additional validation check on the processed data
        sample_data = prices_df.iloc[:, 0].dropna() if len(prices_df.columns) > 0 else pd.Series()
        if len(sample_data) > 0:
            data_range = sample_data.max() - sample_data.min()
            data_mean = abs(sample_data.mean())
            # If data looks like ratings (1-7 scale) or very small values, warn user
            if data_range < 10 and data_mean < 20:
                return jsonify({
                    'success': False,
                    'warning': True,
                    'error': 'Data appears to be survey/rating data (values 1-7), not financial time series. Financial analysis requires price/return data with dates. Please upload data with columns like: Date, Price, Close, Volume, etc.',
                    'validation': validation,
                    'data_info': {
                        'range': float(data_range),
                        'mean': float(data_mean),
                        'sample_values': sample_data.head(10).tolist()
                    }
                }), 400
        
        # Calculate metrics
        metrics = calculate_portfolio_metrics(prices_df)
        
        if 'error' in metrics:
            return jsonify(metrics), 400
        
        # Sanity check metrics - if they're unrealistic, warn user
        if abs(metrics.get('sharpe_ratio', 0)) > 100:
            metrics['warning'] = 'Results may be unrealistic. Your data may not be suitable for financial portfolio analysis.'
        
        return jsonify({
            'success': True,
            'metrics': metrics,
            'assets': price_cols,
            'date_column': date_col if date_col else 'None (using sequential index)'
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Portfolio analysis failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/risk-analysis', methods=['POST'])
def risk_analysis():
    """Calculate risk metrics (VaR, CVaR, Beta, etc.)"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        confidence_level = data.get('confidence_level', 0.95)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'risk_analysis')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        # Get all numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Also try to convert percentage strings and other numeric-like columns
        for col in df.columns:
            if col not in numeric_cols:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_values = sample.astype(str).str.replace('%', '').str.replace(',', '').str.strip()
                        numeric_test = pd.to_numeric(test_values, errors='coerce')
                        if numeric_test.notna().sum() / len(numeric_test) > 0.7:
                            df[col] = pd.to_numeric(df[col].astype(str).str.replace('%', '').str.replace(',', ''), errors='coerce')
                            if col not in numeric_cols:
                                numeric_cols.append(col)
                except:
                    continue
        
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found for risk analysis'}), 400
        
        # Detect return columns or calculate from price columns
        return_cols = []
        price_cols = []
        
        for col in df.columns:
            col_lower = col.lower()
            if 'return' in col_lower and col in numeric_cols:
                return_cols.append(col)
            elif any(x in col_lower for x in ['price', 'close', 'value', 'amount']) and col in numeric_cols:
                price_cols.append(col)
        
        # If no return columns, calculate from price columns
        if not return_cols and price_cols:
            for col in price_cols:
                try:
                    # Check if data looks like prices (should have reasonable range and variation)
                    col_data = df[col].dropna()
                    if len(col_data) > 1:
                        # Check if data is suitable for financial analysis
                        data_range = col_data.max() - col_data.min()
                        data_mean = col_data.mean()
                        # If data looks like ratings (small range, integer-like) or very small values, skip
                        if data_range < 10 and data_mean < 20:
                            continue  # Likely rating/survey data, not financial
                        df[f'{col}_return'] = df[col].pct_change()
                        return_cols.append(f'{col}_return')
                except:
                    continue
        
        # If still no returns, use numeric columns but check if they're suitable
        if not return_cols:
            for col in numeric_cols[:5]:  # Use first 5 numeric columns
                try:
                    col_data = df[col].dropna()
                    if len(col_data) > 1:
                        data_range = col_data.max() - col_data.min()
                        data_mean = col_data.mean()
                        # Skip if data looks like ratings or survey data
                        if data_range < 10 and data_mean < 20:
                            continue
                        # Calculate percentage change
                        df[f'{col}_return'] = df[col].pct_change()
                        return_cols.append(f'{col}_return')
                except:
                    continue
        
        if not return_cols:
            return jsonify({'error': 'Could not calculate returns. Please ensure your data contains numeric values.'}), 400
        
        risk_metrics = {}
        
        for col in return_cols:
            returns = df[col].dropna()
            if len(returns) < 10:  # Reduced minimum requirement
                continue
            
            try:
                var = calculate_var(returns, confidence_level)
                cvar = calculate_cvar(returns, confidence_level)
                volatility = returns.std() * np.sqrt(252) if len(returns) > 1 else 0
                
                risk_metrics[col] = {
                    'var': var,
                    'cvar': cvar,
                    'volatility': float(volatility),
                    'mean_return': float(returns.mean() * 252) if len(returns) > 0 else 0,
                    'skewness': float(returns.skew()) if len(returns) > 2 else 0,
                    'kurtosis': float(returns.kurtosis()) if len(returns) > 3 else 0
                }
            except Exception as e:
                continue
        
        if not risk_metrics:
            return jsonify({'error': 'Could not calculate risk metrics from available data'}), 400
        
        return jsonify({
            'success': True,
            'confidence_level': confidence_level,
            'risk_metrics': risk_metrics
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Risk analysis failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/technical-indicators', methods=['POST'])
def technical_indicators():
    """Calculate technical indicators"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'technical_indicators')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        # Get numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Try to convert percentage strings
        for col in df.columns:
            if col not in numeric_cols:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_values = sample.astype(str).str.replace('%', '').str.replace(',', '').str.strip()
                        numeric_test = pd.to_numeric(test_values, errors='coerce')
                        if numeric_test.notna().sum() / len(numeric_test) > 0.7:
                            df[col] = pd.to_numeric(df[col].astype(str).str.replace('%', '').str.replace(',', ''), errors='coerce')
                            if col not in numeric_cols:
                                numeric_cols.append(col)
                except:
                    continue
        
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found for technical indicators'}), 400
        
        # Detect price column - use first numeric column if no explicit price column
        price_col = None
        volume_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if price_col is None and any(x in col_lower for x in ['close', 'price', 'value', 'amount']):
                if col in numeric_cols:
                    price_col = col
            if volume_col is None and 'volume' in col_lower:
                if col in numeric_cols:
                    volume_col = col
        
        # If no price column found, use first numeric column
        if not price_col and numeric_cols:
            price_col = numeric_cols[0]
        
        if not price_col:
            return jsonify({'error': 'Could not find suitable numeric column for technical indicators'}), 400
        
        # Calculate indicators
        df_with_indicators = calculate_technical_indicators(df, price_col, volume_col)
        
        # Convert to JSON-safe format
        result = df_with_indicators.fillna(0).to_dict(orient='records')
        
        return jsonify({
            'success': True,
            'indicators': result[:100],  # Limit to first 100 rows for response size
            'indicator_names': [col for col in df_with_indicators.columns if col not in df.columns],
            'price_column_used': price_col,
            'total_rows': len(df_with_indicators)
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Technical indicators calculation failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/forecast', methods=['POST'])
def forecast():
    """Financial forecasting using ML models"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        model_type = data.get('model_type', 'prophet')  # 'arima', 'prophet', 'lstm'
        periods = data.get('periods', 30)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        if not ML_MODELS_AVAILABLE:
            return jsonify({'error': 'ML models not available'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'forecast')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        # Detect date and value columns
        date_col = None
        value_col = None
        
        # Try to detect date column
        for col in df.columns:
            col_lower = col.lower()
            if 'date' in col_lower or 'time' in col_lower:
                try:
                    pd.to_datetime(df[col].head(10), errors='raise')
                    date_col = col
                    break
                except:
                    continue
        
        # Get numeric columns for value
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Try to convert percentage strings
        for col in df.columns:
            if col not in numeric_cols:
                try:
                    sample = df[col].dropna().head(100)
                    if len(sample) > 0:
                        test_values = sample.astype(str).str.replace('%', '').str.replace(',', '').str.strip()
                        numeric_test = pd.to_numeric(test_values, errors='coerce')
                        if numeric_test.notna().sum() / len(numeric_test) > 0.7:
                            df[col] = pd.to_numeric(df[col].astype(str).str.replace('%', '').str.replace(',', ''), errors='coerce')
                            if col not in numeric_cols:
                                numeric_cols.append(col)
                except:
                    continue
        
        # Detect value column
        for col in df.columns:
            col_lower = col.lower()
            if value_col is None and any(x in col_lower for x in ['price', 'close', 'value', 'amount', 'revenue']):
                if col in numeric_cols:
                    value_col = col
        
        # If no value column found, use first numeric column
        if not value_col and numeric_cols:
            value_col = numeric_cols[0]
        
        if not value_col:
            return jsonify({'error': 'Could not detect value column. Please ensure your data contains numeric values.'}), 400
        
        # If no date column, create sequential dates
        if not date_col:
            df['Date'] = pd.date_range(start='2020-01-01', periods=len(df), freq='D')
            date_col = 'Date'
        
        # Run forecast based on model type
        if model_type == 'arima':
            result = arima_forecast(df, date_col, value_col, periods)
        elif model_type == 'prophet':
            result = prophet_forecast(df, date_col, value_col, periods)
        elif model_type == 'lstm':
            result = lstm_forecast(df, date_col, value_col, periods)
        else:
            return jsonify({'error': f'Unknown model type: {model_type}'}), 400
        
        if 'error' in result:
            return jsonify(result), 400
        
        return jsonify({
            'success': True,
            'forecast': result
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== Phase 1: Enhanced Features ====================

@finance_bp.route('/asset-allocation', methods=['POST'])
def asset_allocation():
    """Calculate and visualize asset allocation"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data (asset allocation can work on any numeric data, but warn if survey data)
        validation = validate_financial_data(df)
        if validation['is_survey_data']:
            return jsonify({
                'success': False,
                'error': 'Asset allocation on survey/ranking data may produce misleading results. This feature is designed for financial asset values.',
                'validation': validation,
                'suggestion': 'For survey data, consider using descriptive statistics or correlation analysis instead.'
            }), 400
        
        # Get numeric columns (potential assets)
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        # Calculate current allocation (use latest values or averages)
        allocation = {}
        total_value = 0
        
        for col in numeric_cols[:10]:  # Limit to 10 assets
            col_data = df[col].dropna()
            if len(col_data) > 0:
                # Use mean or last value
                value = float(col_data.iloc[-1] if len(col_data) > 0 else col_data.mean())
                if value > 0:  # Only positive values
                    allocation[col] = value
                    total_value += value
        
        if total_value == 0:
            return jsonify({'error': 'No positive asset values found'}), 400
        
        # Calculate percentages
        allocation_pct = {k: (v / total_value * 100) for k, v in allocation.items()}
        
        # Sort by percentage
        sorted_allocation = dict(sorted(allocation_pct.items(), key=lambda x: x[1], reverse=True))
        
        return jsonify({
            'success': True,
            'allocation': sorted_allocation,
            'total_value': total_value,
            'assets': list(sorted_allocation.keys()),
            'percentages': list(sorted_allocation.values())
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Asset allocation failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/correlation-matrix', methods=['POST'])
def correlation_matrix():
    """Calculate correlation matrix for assets"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Get numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if len(numeric_cols) < 2:
            return jsonify({'error': 'Need at least 2 numeric columns for correlation'}), 400
        
        # Calculate correlation
        corr_df = df[numeric_cols[:10]].corr()  # Limit to 10 columns
        
        # Convert to JSON-serializable format
        corr_matrix = corr_df.fillna(0).to_dict()
        
        return jsonify({
            'success': True,
            'correlation_matrix': corr_matrix,
            'assets': list(corr_df.columns),
            'min_correlation': float(corr_df.min().min()),
            'max_correlation': float(corr_df.max().max())
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Correlation matrix failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/financial-ratios', methods=['POST'])
def financial_ratios():
    """Calculate financial ratios (P/E, P/B, ROE, ROA, etc.)"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Try to detect financial statement columns
        ratios = {}
        
        # Profitability Ratios
        revenue_col = None
        profit_col = None
        net_income_col = None
        assets_col = None
        equity_col = None
        
        for col in df.columns:
            col_lower = col.lower()
            if 'revenue' in col_lower or 'sales' in col_lower:
                revenue_col = col
            if 'profit' in col_lower or 'net income' in col_lower or 'earnings' in col_lower:
                profit_col = col
                net_income_col = col
            if 'asset' in col_lower and 'total' in col_lower:
                assets_col = col
            if 'equity' in col_lower or 'shareholder' in col_lower:
                equity_col = col
        
        # Get numeric columns as fallback
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        if revenue_col and revenue_col in numeric_cols:
            revenue = df[revenue_col].dropna()
            if len(revenue) > 0:
                ratios['Average Revenue'] = float(revenue.mean())
                ratios['Total Revenue'] = float(revenue.sum())
        
        if profit_col and profit_col in numeric_cols:
            profit = df[profit_col].dropna()
            if len(profit) > 0:
                ratios['Average Profit'] = float(profit.mean())
                ratios['Total Profit'] = float(profit.sum())
                
                # Gross Margin (if revenue available)
                if revenue_col and revenue_col in numeric_cols:
                    revenue_sum = df[revenue_col].sum()
                    if revenue_sum != 0:
                        ratios['Gross Margin %'] = float((profit.sum() / revenue_sum) * 100)
        
        if assets_col and assets_col in numeric_cols:
            assets = df[assets_col].dropna()
            if len(assets) > 0:
                ratios['Average Assets'] = float(assets.mean())
                ratios['Total Assets'] = float(assets.sum())
                
                # ROA (Return on Assets)
                if net_income_col and net_income_col in numeric_cols:
                    net_income_sum = df[net_income_col].sum()
                    assets_avg = assets.mean()
                    if assets_avg != 0:
                        ratios['ROA %'] = float((net_income_sum / assets_avg) * 100)
        
        if equity_col and equity_col in numeric_cols:
            equity = df[equity_col].dropna()
            if len(equity) > 0:
                ratios['Average Equity'] = float(equity.mean())
                
                # ROE (Return on Equity)
                if net_income_col and net_income_col in numeric_cols:
                    net_income_sum = df[net_income_col].sum()
                    equity_avg = equity.mean()
                    if equity_avg != 0:
                        ratios['ROE %'] = float((net_income_sum / equity_avg) * 100)
        
        # If no specific columns found, calculate basic statistics on numeric columns
        if not ratios and numeric_cols:
            for col in numeric_cols[:5]:
                col_data = df[col].dropna()
                if len(col_data) > 0:
                    ratios[f'{col} - Mean'] = float(col_data.mean())
                    ratios[f'{col} - Std Dev'] = float(col_data.std())
                    ratios[f'{col} - Min'] = float(col_data.min())
                    ratios[f'{col} - Max'] = float(col_data.max())
        
        if not ratios:
            return jsonify({'error': 'Could not calculate financial ratios. Please ensure your data contains financial statement columns (Revenue, Profit, Assets, Equity, etc.)'}), 400
        
        return jsonify({
            'success': True,
            'ratios': ratios,
            'message': 'Financial ratios calculated successfully'
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Financial ratios calculation failed: {str(e)}\n{traceback.format_exc()}'}), 500


# ==================== Phase 2: Advanced Features ====================

@finance_bp.route('/backtest', methods=['POST'])
def backtest():
    """Backtesting engine for trading strategies"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        strategy = data.get('strategy', 'buy_and_hold')  # 'buy_and_hold', 'moving_average', 'momentum'
        initial_capital = data.get('initial_capital', 10000)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'backtest')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        # Get numeric columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found'}), 400
        
        price_col = numeric_cols[0]  # Use first numeric column as price
        prices = df[price_col].dropna()
        
        if len(prices) < 20:
            return jsonify({'error': 'Insufficient data for backtesting (need at least 20 data points)'}), 400
        
        # Detect date column
        date_col = None
        for col in df.columns:
            col_lower = col.lower()
            if 'date' in col_lower or 'time' in col_lower:
                try:
                    pd.to_datetime(df[col].head(10), errors='raise')
                    date_col = col
                    break
                except:
                    continue
        
        if date_col:
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
            df = df.dropna(subset=[date_col])
            df = df.sort_values(date_col)
            prices = df.set_index(date_col)[price_col]
        else:
            prices.index = pd.date_range(start='2020-01-01', periods=len(prices), freq='D')
        
        # Calculate returns
        returns = prices.pct_change().dropna()
        
        # Strategy implementation
        signals = pd.Series(0, index=prices.index)
        positions = pd.Series(0, index=prices.index)
        equity_curve = []
        capital = initial_capital
        shares = 0
        
        if strategy == 'buy_and_hold':
            # Buy and hold: buy at start, sell at end
            shares = capital / prices.iloc[0]
            equity_curve = [(capital, shares * prices.iloc[0])]
            for i in range(1, len(prices)):
                current_value = shares * prices.iloc[i]
                equity_curve.append((i, current_value))
        
        elif strategy == 'moving_average':
            # Moving average crossover: buy when short MA > long MA
            short_ma = prices.rolling(window=10).mean()
            long_ma = prices.rolling(window=30).mean()
            
            for i in range(30, len(prices)):
                if short_ma.iloc[i] > long_ma.iloc[i] and shares == 0:
                    # Buy signal
                    shares = capital / prices.iloc[i]
                    capital = 0
                    signals.iloc[i] = 1
                elif short_ma.iloc[i] < long_ma.iloc[i] and shares > 0:
                    # Sell signal
                    capital = shares * prices.iloc[i]
                    shares = 0
                    signals.iloc[i] = -1
                
                current_value = capital + (shares * prices.iloc[i] if shares > 0 else 0)
                equity_curve.append((i, current_value))
        
        elif strategy == 'momentum':
            # Momentum: buy when price increases, sell when it decreases
            momentum = returns.rolling(window=5).sum()
            
            for i in range(5, len(prices)):
                if momentum.iloc[i] > 0.02 and shares == 0:  # 2% momentum threshold
                    shares = capital / prices.iloc[i]
                    capital = 0
                    signals.iloc[i] = 1
                elif momentum.iloc[i] < -0.02 and shares > 0:
                    capital = shares * prices.iloc[i]
                    shares = 0
                    signals.iloc[i] = -1
                
                current_value = capital + (shares * prices.iloc[i] if shares > 0 else 0)
                equity_curve.append((i, current_value))
        
        # Calculate final metrics
        final_value = capital + (shares * prices.iloc[-1] if shares > 0 else capital)
        total_return = (final_value - initial_capital) / initial_capital
        
        # Calculate drawdown
        equity_series = pd.Series([v[1] for v in equity_curve], index=[prices.index[v[0]] for v in equity_curve])
        cumulative = equity_series
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        max_drawdown = drawdown.min()
        
        # Calculate Sharpe ratio
        strategy_returns = equity_series.pct_change().dropna()
        sharpe = (strategy_returns.mean() / strategy_returns.std() * np.sqrt(252)) if strategy_returns.std() > 0 else 0
        
        return jsonify({
            'success': True,
            'strategy': strategy,
            'initial_capital': initial_capital,
            'final_value': float(final_value),
            'total_return': float(total_return),
            'total_return_pct': float(total_return * 100),
            'max_drawdown': float(max_drawdown),
            'sharpe_ratio': float(sharpe),
            'equity_curve': [{'period': int(v[0]), 'value': float(v[1])} for v in equity_curve],
            'signals': signals.fillna(0).astype(int).tolist(),
            'num_trades': int(abs(signals).sum())
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Backtesting failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/trading-signals', methods=['POST'])
def trading_signals():
    """Generate buy/sell trading signals"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        signal_type = data.get('signal_type', 'rsi')  # 'rsi', 'macd', 'bollinger'
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'trading_signals')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found'}), 400
        
        price_col = numeric_cols[0]
        prices = df[price_col].dropna()
        
        if len(prices) < 20:
            return jsonify({'error': 'Insufficient data for signal generation'}), 400
        
        signals = []
        
        if signal_type == 'rsi':
            # RSI signals: buy when RSI < 30, sell when RSI > 70
            delta = prices.diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))
            
            for i in range(len(rsi)):
                if pd.notna(rsi.iloc[i]):
                    if rsi.iloc[i] < 30:
                        signals.append({'index': i, 'signal': 'BUY', 'value': float(rsi.iloc[i]), 'price': float(prices.iloc[i])})
                    elif rsi.iloc[i] > 70:
                        signals.append({'index': i, 'signal': 'SELL', 'value': float(rsi.iloc[i]), 'price': float(prices.iloc[i])})
        
        elif signal_type == 'macd':
            # MACD signals: buy when MACD crosses above signal, sell when below
            ema_12 = prices.ewm(span=12, adjust=False).mean()
            ema_26 = prices.ewm(span=26, adjust=False).mean()
            macd = ema_12 - ema_26
            signal_line = macd.ewm(span=9, adjust=False).mean()
            
            for i in range(1, len(macd)):
                if pd.notna(macd.iloc[i]) and pd.notna(signal_line.iloc[i]):
                    if macd.iloc[i] > signal_line.iloc[i] and macd.iloc[i-1] <= signal_line.iloc[i-1]:
                        signals.append({'index': i, 'signal': 'BUY', 'value': float(macd.iloc[i]), 'price': float(prices.iloc[i])})
                    elif macd.iloc[i] < signal_line.iloc[i] and macd.iloc[i-1] >= signal_line.iloc[i-1]:
                        signals.append({'index': i, 'signal': 'SELL', 'value': float(macd.iloc[i]), 'price': float(prices.iloc[i])})
        
        elif signal_type == 'bollinger':
            # Bollinger Bands: buy when price touches lower band, sell when touches upper band
            sma = prices.rolling(window=20).mean()
            std = prices.rolling(window=20).std()
            upper_band = sma + (std * 2)
            lower_band = sma - (std * 2)
            
            for i in range(20, len(prices)):
                if prices.iloc[i] <= lower_band.iloc[i]:
                    signals.append({'index': i, 'signal': 'BUY', 'value': float(prices.iloc[i]), 'price': float(prices.iloc[i])})
                elif prices.iloc[i] >= upper_band.iloc[i]:
                    signals.append({'index': i, 'signal': 'SELL', 'value': float(prices.iloc[i]), 'price': float(prices.iloc[i])})
        
        return jsonify({
            'success': True,
            'signal_type': signal_type,
            'signals': signals[:50],  # Limit to 50 signals
            'total_signals': len(signals),
            'buy_signals': len([s for s in signals if s['signal'] == 'BUY']),
            'sell_signals': len([s for s in signals if s['signal'] == 'SELL'])
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Trading signals failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/position-sizing', methods=['POST'])
def position_sizing():
    """Calculate optimal position sizing"""
    try:
        data = request.get_json()
        account_balance = data.get('account_balance', 10000)
        risk_per_trade = data.get('risk_per_trade', 0.02)  # 2% risk per trade
        entry_price = data.get('entry_price')
        stop_loss_price = data.get('stop_loss_price')
        
        if not entry_price or not stop_loss_price:
            return jsonify({'error': 'Entry price and stop loss price required'}), 400
        
        # Calculate position size
        risk_amount = account_balance * risk_per_trade
        price_risk = abs(entry_price - stop_loss_price)
        
        if price_risk == 0:
            return jsonify({'error': 'Entry and stop loss prices cannot be the same'}), 400
        
        shares = risk_amount / price_risk
        position_value = shares * entry_price
        
        # Calculate risk/reward if target price provided
        target_price = data.get('target_price')
        risk_reward_ratio = None
        if target_price:
            potential_profit = abs(target_price - entry_price)
            risk_reward_ratio = potential_profit / price_risk
        
        return jsonify({
            'success': True,
            'account_balance': account_balance,
            'risk_per_trade_pct': risk_per_trade * 100,
            'risk_amount': float(risk_amount),
            'entry_price': entry_price,
            'stop_loss_price': stop_loss_price,
            'price_risk': float(price_risk),
            'shares': int(shares),
            'position_value': float(position_value),
            'position_pct_of_account': float((position_value / account_balance) * 100),
            'risk_reward_ratio': float(risk_reward_ratio) if risk_reward_ratio else None,
            'max_loss': float(risk_amount),
            'max_loss_pct': float(risk_per_trade * 100)
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Position sizing failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/portfolio-optimization', methods=['POST'])
def portfolio_optimization():
    """Portfolio optimization using Modern Portfolio Theory"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        risk_free_rate = data.get('risk_free_rate', 0.02)  # 2% risk-free rate
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'portfolio_optimization')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 2:
            return jsonify({'error': 'Need at least 2 assets for portfolio optimization'}), 400
        
        # Limit to 5 assets for performance
        assets = numeric_cols[:5]
        returns_df = df[assets].pct_change().dropna()
        
        if len(returns_df) < 30:
            return jsonify({'error': 'Insufficient data for optimization (need at least 30 periods)'}), 400
        
        # Calculate expected returns and covariance matrix
        expected_returns = returns_df.mean() * 252  # Annualized
        cov_matrix = returns_df.cov() * 252  # Annualized
        
        # Generate random portfolios for efficient frontier
        num_portfolios = 1000
        results = []
        
        for _ in range(num_portfolios):
            # Random weights
            weights = np.random.random(len(assets))
            weights /= np.sum(weights)
            
            # Portfolio metrics
            portfolio_return = np.dot(weights, expected_returns)
            portfolio_std = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
            sharpe = (portfolio_return - risk_free_rate) / portfolio_std if portfolio_std > 0 else 0
            
            results.append({
                'weights': weights.tolist(),
                'return': float(portfolio_return),
                'risk': float(portfolio_std),
                'sharpe': float(sharpe)
            })
        
        # Find optimal portfolio (max Sharpe ratio)
        optimal = max(results, key=lambda x: x['sharpe'])
        
        # Calculate CAPM beta (simplified - using first asset as market proxy)
        if len(assets) > 1:
            market_returns = returns_df[assets[0]]
            betas = {}
            for asset in assets[1:]:
                asset_returns = returns_df[asset]
                covariance = np.cov(asset_returns, market_returns)[0][1]
                market_variance = np.var(market_returns)
                betas[asset] = float(covariance / market_variance) if market_variance > 0 else 0
        else:
            betas = {}
        
        return jsonify({
            'success': True,
            'assets': assets,
            'optimal_portfolio': {
                'weights': {assets[i]: float(optimal['weights'][i]) for i in range(len(assets))},
                'expected_return': optimal['return'],
                'risk': optimal['risk'],
                'sharpe_ratio': optimal['sharpe']
            },
            'efficient_frontier': results[:100],  # Return first 100 for visualization
            'betas': betas,
            'risk_free_rate': risk_free_rate
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Portfolio optimization failed: {str(e)}\n{traceback.format_exc()}'}), 500


# ==================== Phase 3: Advanced Features ====================

@finance_bp.route('/garch-volatility', methods=['POST'])
def garch_volatility():
    """GARCH volatility forecasting"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        forecast_periods = data.get('forecast_periods', 30)
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'garch_volatility')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found'}), 400
        
        price_col = numeric_cols[0]
        prices = df[price_col].dropna()
        
        if len(prices) < 50:
            return jsonify({'error': 'Insufficient data for GARCH (need at least 50 data points)'}), 400
        
        # Calculate returns
        returns = prices.pct_change().dropna()
        
        # Simple GARCH(1,1) model approximation
        # Using EWMA as a simplified GARCH approximation
        alpha = 0.1  # Weight for recent volatility
        beta = 0.85  # Weight for long-term volatility
        omega = 0.05  # Constant
        
        # Initialize volatility
        volatility = []
        var_prev = returns.var()
        
        for i in range(len(returns)):
            if i == 0:
                var_t = omega + alpha * (returns.iloc[i] ** 2) + beta * var_prev
            else:
                var_t = omega + alpha * (returns.iloc[i-1] ** 2) + beta * var_prev
            volatility.append(np.sqrt(var_t))
            var_prev = var_t
        
        # Forecast future volatility
        forecast_volatility = []
        last_vol = volatility[-1]
        last_return_sq = returns.iloc[-1] ** 2
        
        for i in range(forecast_periods):
            var_forecast = omega + alpha * last_return_sq + beta * last_vol
            forecast_volatility.append(np.sqrt(var_forecast))
            last_vol = var_forecast
            last_return_sq = 0  # Assume no return in forecast
        
        return jsonify({
            'success': True,
            'historical_volatility': volatility[-30:],  # Last 30 periods
            'forecast_volatility': forecast_volatility,
            'current_volatility': float(volatility[-1]),
            'forecast_periods': forecast_periods,
            'mean_forecast_volatility': float(np.mean(forecast_volatility))
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'GARCH volatility forecasting failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/black-scholes', methods=['POST'])
def black_scholes():
    """Black-Scholes option pricing"""
    try:
        from scipy.stats import norm
        
        data = request.get_json()
        S = data.get('spot_price')  # Current stock price
        K = data.get('strike_price')  # Strike price
        T = data.get('time_to_expiry')  # Time to expiry (in years)
        r = data.get('risk_free_rate', 0.02)  # Risk-free rate
        sigma = data.get('volatility')  # Volatility
        option_type = data.get('option_type', 'call')  # 'call' or 'put'
        
        if None in [S, K, T, sigma]:
            return jsonify({'error': 'Missing required parameters: spot_price, strike_price, time_to_expiry, volatility'}), 400
        
        # Black-Scholes formula
        d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        if option_type.lower() == 'call':
            price = S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
            delta = norm.cdf(d1)
            gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
            theta = (-S * norm.pdf(d1) * sigma / (2 * np.sqrt(T)) - r * K * np.exp(-r * T) * norm.cdf(d2)) / 365
            vega = S * norm.pdf(d1) * np.sqrt(T) / 100
            rho = K * T * np.exp(-r * T) * norm.cdf(d2) / 100
        else:  # put
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)
            delta = -norm.cdf(-d1)
            gamma = norm.pdf(d1) / (S * sigma * np.sqrt(T))
            theta = (-S * norm.pdf(d1) * sigma / (2 * np.sqrt(T)) + r * K * np.exp(-r * T) * norm.cdf(-d2)) / 365
            vega = S * norm.pdf(d1) * np.sqrt(T) / 100
            rho = -K * T * np.exp(-r * T) * norm.cdf(-d2) / 100
        
        return jsonify({
            'success': True,
            'option_type': option_type,
            'spot_price': S,
            'strike_price': K,
            'time_to_expiry': T,
            'risk_free_rate': r,
            'volatility': sigma,
            'option_price': float(price),
            'greeks': {
                'delta': float(delta),
                'gamma': float(gamma),
                'theta': float(theta),
                'vega': float(vega),
                'rho': float(rho)
            },
            'intrinsic_value': float(max(S - K, 0) if option_type == 'call' else max(K - S, 0)),
            'time_value': float(price - max(S - K, 0) if option_type == 'call' else price - max(K - S, 0))
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Black-Scholes calculation failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/export-report', methods=['POST'])
def export_report():
    """Export analysis report to CSV/Excel"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        report_type = data.get('report_type', 'portfolio')  # 'portfolio', 'risk', 'technical', etc.
        format_type = data.get('format', 'csv')  # 'csv' or 'excel'
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Generate report based on type
        timestamp = int(datetime.now().timestamp())
        
        if report_type == 'portfolio':
            # Portfolio summary report
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            report_df = pd.DataFrame({
                'Metric': ['Total Rows', 'Total Columns', 'Date Range', 'Assets'],
                'Value': [
                    len(df),
                    len(df.columns),
                    f"{df.index[0] if hasattr(df.index[0], 'strftime') else 'N/A'} to {df.index[-1] if hasattr(df.index[-1], 'strftime') else 'N/A'}",
                    ', '.join(numeric_cols[:5])
                ]
            })
        elif report_type == 'summary':
            # General summary statistics
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            report_data = []
            for col in numeric_cols[:10]:
                col_data = df[col].dropna()
                if len(col_data) > 0:
                    report_data.append({
                        'Column': col,
                        'Mean': float(col_data.mean()),
                        'Std Dev': float(col_data.std()),
                        'Min': float(col_data.min()),
                        'Max': float(col_data.max()),
                        'Count': int(len(col_data))
                    })
            report_df = pd.DataFrame(report_data)
        else:
            # Default: export original data
            report_df = df
        
        # Save report
        if format_type == 'excel':
            report_filename = f"finance_report_{report_type}_{timestamp}.xlsx"
            report_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], report_filename)
            report_df.to_excel(report_filepath, index=False)
        else:  # csv
            report_filename = f"finance_report_{report_type}_{timestamp}.csv"
            report_filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], report_filename)
            report_df.to_csv(report_filepath, index=False, encoding='utf-8-sig')
        
        return jsonify({
            'success': True,
            'report_file': report_filename,
            'report_type': report_type,
            'format': format_type,
            'rows': len(report_df),
            'columns': len(report_df.columns),
            'message': f'Report exported successfully as {report_filename}'
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Report export failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/performance-attribution', methods=['POST'])
def performance_attribution():
    """Performance attribution analysis"""
    try:
        data = request.get_json()
        filename = data.get('filename')
        
        if not filename:
            return jsonify({'error': 'Filename required'}), 400
        
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        if not os.path.exists(filepath):
            return jsonify({'error': 'File not found'}), 404
        
        df = load_data_file(filepath)
        if df is None:
            return jsonify({'error': 'Could not load file'}), 400
        
        # Validate data
        validation = validate_financial_data(df)
        is_allowed, error_msg = check_feature_allowed(validation, 'performance_attribution')
        
        if not is_allowed:
            return jsonify({
                'success': False,
                'error': error_msg,
                'validation': validation
            }), 400
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 1:
            return jsonify({'error': 'No numeric columns found'}), 400
        
        # Calculate returns for each asset
        returns_df = df[numeric_cols[:5]].pct_change().dropna()
        
        if len(returns_df) < 10:
            return jsonify({'error': 'Insufficient data for attribution'}), 400
        
        # Equal-weighted portfolio
        portfolio_returns = returns_df.mean(axis=1)
        
        # Attribution by asset
        attribution = {}
        total_portfolio_return = (1 + portfolio_returns).prod() - 1
        
        for col in returns_df.columns:
            asset_returns = returns_df[col]
            asset_total_return = (1 + asset_returns).prod() - 1
            asset_weight = 1.0 / len(returns_df.columns)  # Equal weight
            
            # Contribution to portfolio return
            contribution = asset_weight * asset_total_return
            
            attribution[col] = {
                'weight': float(asset_weight),
                'total_return': float(asset_total_return),
                'contribution': float(contribution),
                'contribution_pct': float((contribution / total_portfolio_return) * 100) if total_portfolio_return != 0 else 0
            }
        
        return jsonify({
            'success': True,
            'portfolio_total_return': float(total_portfolio_return),
            'attribution': attribution,
            'top_contributor': max(attribution.items(), key=lambda x: abs(x[1]['contribution']))[0],
            'bottom_contributor': min(attribution.items(), key=lambda x: abs(x[1]['contribution']))[0]
        })
    except Exception as e:
        import traceback
        return jsonify({'error': f'Performance attribution failed: {str(e)}\n{traceback.format_exc()}'}), 500


@finance_bp.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({
        'status': 'healthy',
        'ml_models_available': ML_MODELS_AVAILABLE
    })

