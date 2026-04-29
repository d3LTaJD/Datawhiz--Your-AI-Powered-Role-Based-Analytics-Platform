"""
Advanced ML and Deep Learning Models for DataWhiz
Includes ARIMA, Prophet, LSTM, CNN, and Autoencoder models
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Import StandardScaler for LSTM
try:
    from sklearn.preprocessing import StandardScaler
except ImportError:
    StandardScaler = None

# Try to import optional dependencies
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    print("[WARNING] Prophet not available. Install with: pip install prophet")

try:
    from statsmodels.tsa.arima.model import ARIMA
    from statsmodels.tsa.stattools import adfuller
    ARIMA_AVAILABLE = True
except ImportError:
    ARIMA_AVAILABLE = False
    print("[WARNING] statsmodels not available. Install with: pip install statsmodels")

try:
    import tensorflow as tf
    # Suppress TensorFlow deprecation warnings
    tf.get_logger().setLevel('ERROR')
    import os
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # Suppress INFO and WARNING messages
    
    from tensorflow import keras
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import LSTM, Dense, Dropout, Conv1D, MaxPooling1D, Flatten, Reshape
    from tensorflow.keras.optimizers import Adam
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("[WARNING] TensorFlow not available. Install with: pip install tensorflow")


def arima_forecast(df, date_col, value_col, periods=30, order=(1, 1, 1)):
    """
    ARIMA time series forecasting
    
    Args:
        df: DataFrame with time series data
        date_col: Column name for dates
        value_col: Column name for values to forecast
        periods: Number of periods to forecast
        order: ARIMA order (p, d, q)
    
    Returns:
        Dictionary with forecast results
    """
    if not ARIMA_AVAILABLE:
        return {'error': 'ARIMA not available. Install statsmodels.'}
    
    try:
        # Prepare data
        df_ts = df[[date_col, value_col]].copy()
        df_ts[date_col] = pd.to_datetime(df_ts[date_col])
        df_ts = df_ts.sort_values(date_col)
        df_ts = df_ts.set_index(date_col)
        df_ts = df_ts[value_col].dropna()
        
        if len(df_ts) < 10:
            return {'error': 'Insufficient data for ARIMA (need at least 10 points)'}
        
        # Check stationarity
        adf_result = adfuller(df_ts)
        is_stationary = adf_result[1] < 0.05
        
        # Fit ARIMA model
        model = ARIMA(df_ts, order=order)
        fitted_model = model.fit()
        
        # Forecast
        forecast = fitted_model.forecast(steps=periods)
        forecast_index = pd.date_range(start=df_ts.index[-1] + timedelta(days=1), periods=periods, freq='D')
        
        # Get confidence intervals
        forecast_ci = fitted_model.get_forecast(steps=periods).conf_int()
        
        return {
            'model_type': 'ARIMA',
            'status': 'success',
            'is_stationary': is_stationary,
            'aic': float(fitted_model.aic),
            'forecast': {
                'dates': [d.strftime('%Y-%m-%d') for d in forecast_index],
                'values': forecast.tolist(),
                'lower_bound': forecast_ci.iloc[:, 0].tolist(),
                'upper_bound': forecast_ci.iloc[:, 1].tolist()
            },
            'historical': {
                'dates': [d.strftime('%Y-%m-%d') for d in df_ts.index],
                'values': df_ts.tolist()
            },
            'metrics': {
                'mae': float(np.mean(np.abs(fitted_model.resid))),
                'rmse': float(np.sqrt(np.mean(fitted_model.resid**2)))
            }
        }
    except Exception as e:
        return {'error': f'ARIMA forecast failed: {str(e)}'}


def prophet_forecast(df, date_col, value_col, periods=30):
    """
    Prophet time series forecasting (Facebook Prophet)
    
    Args:
        df: DataFrame with time series data
        date_col: Column name for dates
        value_col: Column name for values to forecast
        periods: Number of periods to forecast
    
    Returns:
        Dictionary with forecast results
    """
    if not PROPHET_AVAILABLE:
        return {'error': 'Prophet not available. Install prophet.'}
    
    try:
        # Prepare data for Prophet
        df_prophet = df[[date_col, value_col]].copy()
        df_prophet[date_col] = pd.to_datetime(df_prophet[date_col])
        df_prophet = df_prophet.sort_values(date_col)
        df_prophet = df_prophet.rename(columns={date_col: 'ds', value_col: 'y'})
        df_prophet = df_prophet.dropna()
        
        if len(df_prophet) < 10:
            return {'error': 'Insufficient data for Prophet (need at least 10 points)'}
        
        # Fit Prophet model
        model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=True,
            daily_seasonality=False,
            seasonality_mode='multiplicative'
        )
        model.fit(df_prophet)
        
        # Create future dataframe
        future = model.make_future_dataframe(periods=periods)
        
        # Forecast
        forecast = model.predict(future)
        
        # Extract forecast data
        forecast_data = forecast.tail(periods)
        
        return {
            'model_type': 'Prophet',
            'status': 'success',
            'forecast': {
                'dates': [d.strftime('%Y-%m-%d') for d in forecast_data['ds']],
                'values': forecast_data['yhat'].tolist(),
                'lower_bound': forecast_data['yhat_lower'].tolist(),
                'upper_bound': forecast_data['yhat_upper'].tolist()
            },
            'historical': {
                'dates': [d.strftime('%Y-%m-%d') for d in df_prophet['ds']],
                'values': df_prophet['y'].tolist()
            },
            'components': {
                'trend': forecast_data['trend'].tolist(),
                'seasonal': forecast_data['yearly'].tolist() if 'yearly' in forecast_data.columns else None
            },
            'metrics': {
                'mape': float(np.mean(np.abs((df_prophet['y'] - model.predict(df_prophet)['yhat']) / df_prophet['y'])) * 100)
            }
        }
    except Exception as e:
        return {'error': f'Prophet forecast failed: {str(e)}'}


def lstm_forecast(df, date_col, value_col, periods=30, lookback=60, epochs=50):
    """
    LSTM neural network for time series forecasting
    
    Args:
        df: DataFrame with time series data
        date_col: Column name for dates
        value_col: Column name for values to forecast
        periods: Number of periods to forecast
        lookback: Number of previous time steps to use
        epochs: Number of training epochs
    
    Returns:
        Dictionary with forecast results
    """
    if not TENSORFLOW_AVAILABLE:
        return {'error': 'TensorFlow not available. Install tensorflow.'}
    
    try:
        # Prepare data
        df_ts = df[[date_col, value_col]].copy()
        df_ts[date_col] = pd.to_datetime(df_ts[date_col])
        df_ts = df_ts.sort_values(date_col)
        df_ts = df_ts.set_index(date_col)
        df_ts = df_ts[value_col].dropna()
        
        if len(df_ts) < lookback + 10:
            return {'error': f'Insufficient data for LSTM (need at least {lookback + 10} points)'}
        
        if StandardScaler is None:
            return {'error': 'StandardScaler not available. Install scikit-learn.'}
        
        # Normalize data
        values = df_ts.values.reshape(-1, 1)
        scaler = StandardScaler()
        values_scaled = scaler.fit_transform(values)
        
        # Create sequences
        def create_sequences(data, lookback):
            X, y = [], []
            for i in range(lookback, len(data)):
                X.append(data[i-lookback:i, 0])
                y.append(data[i, 0])
            return np.array(X), np.array(y)
        
        X, y = create_sequences(values_scaled, lookback)
        
        # Split data
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        # Reshape for LSTM
        X_train = X_train.reshape((X_train.shape[0], X_train.shape[1], 1))
        X_test = X_test.reshape((X_test.shape[0], X_test.shape[1], 1))
        
        # Build LSTM model
        model = Sequential([
            LSTM(50, return_sequences=True, input_shape=(lookback, 1)),
            Dropout(0.2),
            LSTM(50, return_sequences=False),
            Dropout(0.2),
            Dense(1)
        ])
        
        model.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
        
        # Train model
        history = model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=32,
            validation_data=(X_test, y_test),
            verbose=0
        )
        
        # Make predictions on test set
        train_predictions = model.predict(X_train, verbose=0)
        test_predictions = model.predict(X_test, verbose=0)
        
        # Forecast future values
        last_sequence = values_scaled[-lookback:].reshape(1, lookback, 1)
        future_predictions = []
        
        for _ in range(periods):
            next_pred = model.predict(last_sequence, verbose=0)
            future_predictions.append(next_pred[0, 0])
            # Update sequence
            last_sequence = np.append(last_sequence[:, 1:, :], next_pred.reshape(1, 1, 1), axis=1)
        
        # Inverse transform
        future_predictions = scaler.inverse_transform(np.array(future_predictions).reshape(-1, 1))
        train_predictions = scaler.inverse_transform(train_predictions)
        test_predictions = scaler.inverse_transform(test_predictions)
        
        # Generate future dates
        last_date = df_ts.index[-1]
        future_dates = pd.date_range(start=last_date + timedelta(days=1), periods=periods, freq='D')
        
        # Calculate metrics
        from sklearn.metrics import mean_absolute_error, mean_squared_error
        mae = mean_absolute_error(y_test, scaler.inverse_transform(test_predictions))
        rmse = np.sqrt(mean_squared_error(y_test, scaler.inverse_transform(test_predictions)))
        
        return {
            'model_type': 'LSTM',
            'status': 'success',
            'forecast': {
                'dates': [d.strftime('%Y-%m-%d') for d in future_dates],
                'values': future_predictions.flatten().tolist()
            },
            'historical': {
                'dates': [d.strftime('%Y-%m-%d') for d in df_ts.index],
                'values': df_ts.tolist()
            },
            'train_predictions': train_predictions.flatten().tolist(),
            'test_predictions': test_predictions.flatten().tolist(),
            'metrics': {
                'mae': float(mae),
                'rmse': float(rmse),
                'train_loss': float(history.history['loss'][-1]),
                'val_loss': float(history.history['val_loss'][-1])
            }
        }
    except Exception as e:
        return {'error': f'LSTM forecast failed: {str(e)}'}


def cnn_anomaly_detection(df, value_cols, threshold_percentile=95):
    """
    CNN-based anomaly detection for multivariate time series
    
    Args:
        df: DataFrame with time series data
        value_cols: List of column names to analyze
        threshold_percentile: Percentile for anomaly threshold
    
    Returns:
        Dictionary with anomaly detection results
    """
    if not TENSORFLOW_AVAILABLE:
        return {'error': 'TensorFlow not available. Install tensorflow.'}
    
    try:
        # Prepare data
        df_data = df[value_cols].copy()
        df_data = df_data.dropna()
        
        if len(df_data) < 50:
            return {'error': 'Insufficient data for CNN anomaly detection (need at least 50 points)'}
        
        # Normalize
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        data_scaled = scaler.fit_transform(df_data)
        
        # Create sequences
        sequence_length = 10
        X = []
        for i in range(sequence_length, len(data_scaled)):
            X.append(data_scaled[i-sequence_length:i])
        X = np.array(X)
        
        # Build CNN model
        model = Sequential([
            Conv1D(filters=64, kernel_size=3, activation='relu', input_shape=(sequence_length, len(value_cols))),
            MaxPooling1D(pool_size=2),
            Conv1D(filters=32, kernel_size=3, activation='relu'),
            MaxPooling1D(pool_size=2),
            Flatten(),
            Dense(50, activation='relu'),
            Dense(len(value_cols))
        ])
        
        model.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
        
        # Train model
        model.fit(X, X[:, -1, :], epochs=20, batch_size=32, verbose=0)
        
        # Predict and calculate reconstruction error
        predictions = model.predict(X, verbose=0)
        reconstruction_error = np.mean(np.abs(predictions - X[:, -1, :]), axis=1)
        
        # Identify anomalies
        threshold = np.percentile(reconstruction_error, threshold_percentile)
        anomalies = reconstruction_error > threshold
        
        anomaly_indices = np.where(anomalies)[0] + sequence_length
        
        return {
            'model_type': 'CNN Anomaly Detection',
            'status': 'success',
            'total_points': len(df_data),
            'anomalies_detected': int(anomalies.sum()),
            'anomaly_rate': float(anomalies.sum() / len(anomalies)),
            'threshold': float(threshold),
            'anomaly_indices': anomaly_indices.tolist(),
            'reconstruction_errors': reconstruction_error.tolist(),
            'anomaly_scores': reconstruction_error.tolist()
        }
    except Exception as e:
        return {'error': f'CNN anomaly detection failed: {str(e)}'}


def autoencoder_anomaly_detection(df, value_cols, encoding_dim=32, threshold_percentile=95):
    """
    Autoencoder for anomaly detection
    
    Args:
        df: DataFrame with data
        value_cols: List of column names to analyze
        encoding_dim: Dimension of encoding layer
        threshold_percentile: Percentile for anomaly threshold
    
    Returns:
        Dictionary with anomaly detection results
    """
    if not TENSORFLOW_AVAILABLE:
        return {'error': 'TensorFlow not available. Install tensorflow.'}
    
    try:
        # Prepare data
        df_data = df[value_cols].copy()
        df_data = df_data.dropna()
        
        if len(df_data) < 50:
            return {'error': 'Insufficient data for autoencoder (need at least 50 points)'}
        
        # Normalize
        from sklearn.preprocessing import StandardScaler
        scaler = StandardScaler()
        data_scaled = scaler.fit_transform(df_data)
        
        # Build autoencoder
        input_dim = len(value_cols)
        
        # Encoder
        input_layer = keras.Input(shape=(input_dim,))
        encoded = Dense(encoding_dim * 2, activation='relu')(input_layer)
        encoded = Dense(encoding_dim, activation='relu')(encoded)
        
        # Decoder
        decoded = Dense(encoding_dim * 2, activation='relu')(encoded)
        decoded = Dense(input_dim, activation='sigmoid')(decoded)
        
        autoencoder = keras.Model(input_layer, decoded)
        autoencoder.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
        
        # Train
        autoencoder.fit(data_scaled, data_scaled, epochs=50, batch_size=32, verbose=0, validation_split=0.2)
        
        # Predict and calculate reconstruction error
        predictions = autoencoder.predict(data_scaled, verbose=0)
        reconstruction_error = np.mean(np.abs(predictions - data_scaled), axis=1)
        
        # Identify anomalies
        threshold = np.percentile(reconstruction_error, threshold_percentile)
        anomalies = reconstruction_error > threshold
        
        return {
            'model_type': 'Autoencoder Anomaly Detection',
            'status': 'success',
            'total_points': len(df_data),
            'anomalies_detected': int(anomalies.sum()),
            'anomaly_rate': float(anomalies.sum() / len(anomalies)),
            'threshold': float(threshold),
            'anomaly_indices': np.where(anomalies)[0].tolist(),
            'reconstruction_errors': reconstruction_error.tolist(),
            'anomaly_scores': reconstruction_error.tolist()
        }
    except Exception as e:
        return {'error': f'Autoencoder anomaly detection failed: {str(e)}'}



