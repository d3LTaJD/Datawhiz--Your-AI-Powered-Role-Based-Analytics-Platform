"""
DataWhiz Flask Application Factory
"""
from flask import Flask, jsonify
from flask_cors import CORS
import os
import json
import math
import numpy as np
import warnings

# Suppress TensorFlow warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # Suppress INFO and WARNING messages from TensorFlow

# Suppress TensorFlow deprecation warnings if TensorFlow is available
try:
    import tensorflow as tf
    tf.get_logger().setLevel('ERROR')
except ImportError:
    pass

# Flask 2.3+ uses DefaultJSONProvider instead of json_encoder
try:
    from flask.json.provider import DefaultJSONProvider

    class NaNSafeJSONProvider(DefaultJSONProvider):
        """JSON provider that converts NaN/Inf to null for safe serialization."""
        def default(self, obj):
            if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
                return None
            if isinstance(obj, (np.floating,)):
                f = float(obj)
                if math.isnan(f) or math.isinf(f):
                    return None
                return f
            if isinstance(obj, (np.integer,)):
                return int(obj)
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            return super().default(obj)

    _use_new_provider = True
except ImportError:
    # Older Flask (<2.3) — use the legacy json_encoder
    class NaNEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
                return None
            return super().default(obj)
    _use_new_provider = False

def create_app():
    """Create and configure the Flask application"""
    app = Flask(__name__)
    
    # Configure CORS - Allow all origins for Electron app compatibility
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)
    
    # Configure upload settings
    # Use absolute path relative to backend directory to work in both dev and packaged modes
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    upload_folder = os.path.join(backend_dir, 'uploads')
    app.config['UPLOAD_FOLDER'] = upload_folder
    app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB (increased for large datasets)
    app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False  # Smaller JSON responses
    
    # Set custom JSON serializer (compatible with both old and new Flask)
    if _use_new_provider:
        app.json_provider_class = NaNSafeJSONProvider
        app.json = NaNSafeJSONProvider(app)
    else:
        app.json_encoder = NaNEncoder  # type: ignore[assignment]
    
    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register blueprints
    from app.api.upload_routes import upload_bp
    from app.api.business_routes import business_bp
    from app.api.analytics_routes import analytics_bp
    from app.api.finance_routes import finance_bp
    from app.api.ai_routes import ai_bp
    
    app.register_blueprint(upload_bp)
    app.register_blueprint(business_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(finance_bp)
    app.register_blueprint(ai_bp)
    
    # Start loading the local AI model in the background
    from app.core.ai_handler import initialize_ai
    initialize_ai()
    
    # Basic routes
    @app.route('/', methods=['GET'])
    def root():
        """Root endpoint - API information"""
        return jsonify({
            'message': 'DataWhiz Backend API',
            'version': '1.0.0',
            'domains': ['business', 'finance'],
            'endpoints': {
                'upload': '/api/upload',
                'preview': '/api/preview/<filename>',
                'data': '/api/data/<filename>',
                'business_quality': '/api/business/quality-check',
                'business_clean': '/api/business/clean-data',
                'business_transform': '/api/business/transform-data',
                'business_analyze': '/api/business/analyze',
                'analytics_revenue': '/api/analytics/revenue/total',
                'analytics_trends': '/api/analytics/revenue/trends',
                'analytics_rfm': '/api/analytics/customer/rfm',
                'analytics_products': '/api/analytics/products/top',
                'analytics_geographic': '/api/analytics/geographic/analysis',
                'analytics_ml': '/api/analytics/ml/*',
                'finance_portfolio': '/api/finance/portfolio-analysis',
                'finance_risk': '/api/finance/risk-analysis',
                'finance_technical': '/api/finance/technical-indicators',
                'finance_forecast': '/api/finance/forecast'
            }
        })
    
    @app.route('/favicon.ico', methods=['GET'])
    def favicon():
        """Handle favicon requests"""
        from flask import abort
        abort(404)
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'message': 'DataWhiz Backend is running'
        })
    

    @app.route('/api/datasets', methods=['GET'])
    def list_datasets():
        """List available sample datasets"""
        import os, json, glob
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        datasets_dir = os.path.join(project_root, 'datasets')
        catalog_path = os.path.join(datasets_dir, 'datasets_catalog.json')

        catalog_entries = {}
        try:
            with open(catalog_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                for entry in data.get('datasets', []):
                    catalog_entries[entry['filename']] = entry
        except Exception:
            pass

        allowed_exts = {'.csv', '.xlsx', '.xls'}
        results = []
        try:
            for fname in os.listdir(datasets_dir):
                ext = os.path.splitext(fname)[1].lower()
                if ext not in allowed_exts:
                    continue
                if 'healthcare' in fname.lower() or 'medical' in fname.lower():
                    continue
                if fname in catalog_entries:
                    results.append(catalog_entries[fname])
                else:
                    base = os.path.splitext(fname)[0].replace('_', ' ').replace('-', ' ')
                    base = ' '.join(w.capitalize() for w in base.split())
                    category = 'finance' if any(k in fname.lower() for k in ['finance','stock','portfolio','budget']) else 'business'
                    results.append({
                        'id': fname.lower().replace(' ', '_'),
                        'filename': fname,
                        'name': base,
                        'category': category,
                        'description': 'Dataset: ' + fname,
                        'keywords': [category],
                        'rows': 0, 'columns': 0, 'features': [], 'use_cases': []
                    })
        except Exception as e:
            return jsonify({'error': str(e), 'datasets': []}), 500

        return jsonify({'datasets': results, 'count': len(results)})

    @app.route('/api/download-dataset/<path:filename>', methods=['GET'])
    def download_dataset(filename):
        """Serve a sample dataset file"""
        from flask import send_from_directory, abort
        if '..' in filename or 'healthcare' in filename.lower():
            abort(403)
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        datasets_dir = os.path.join(project_root, 'datasets')
        if not os.path.exists(os.path.join(datasets_dir, filename)):
            abort(404)
        return send_from_directory(datasets_dir, filename, as_attachment=True)

    # --- GLOBAL EXCEPTION LOGGER ---
    import traceback
    @app.errorhandler(Exception)
    def handle_exception(e):
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException):
            return e
        try:
            with open(os.path.join(project_root, "backend", "crash.log"), "a", encoding="utf-8") as f:
                f.write(f"\n--- UNHANDLED EXCEPTION ---\n")
                f.write(traceback.format_exc())
                f.write("\n")
        except: pass
        return jsonify({
            "error": "Internal Server Error",
            "message": str(e)
        }), 500

    return app