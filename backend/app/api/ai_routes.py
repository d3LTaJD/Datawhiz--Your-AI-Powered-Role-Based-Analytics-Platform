from flask import Blueprint, jsonify, request
from ..core.ai_handler import get_model_status, generate_business_narrative, generate_ai_visualization, generate_ai_chat_response

ai_bp = Blueprint('ai', __name__)

@ai_bp.route('/api/ai/status', methods=['GET'])
def ai_status():
    """Check if the local AI model is loaded and ready."""
    return jsonify(get_model_status())

@ai_bp.route('/api/ai/narrate', methods=['POST'])
def ai_narrate():
    """
    Generate an AI executive briefing from business metrics.
    Expects JSON body with the key business metrics from the dashboard.
    """
    try:
        status = get_model_status()
        if not status['ready']:
            if status['loading']:
                return jsonify({'error': 'AI model is still loading, please wait a moment...', 'loading': True}), 202
            if not status['model_exists']:
                return jsonify({'error': 'AI model not found. Run prepare_ai.py to set up.'}), 503
            if status['error']:
                return jsonify({'error': f"AI model failed to load: {status['error']}"}), 503
            return jsonify({'error': 'AI model not ready yet.'}), 503

        data = request.get_json()
        if not data:
            return jsonify({'error': 'No metrics data provided'}), 400

        narrative = generate_business_narrative(data)
        if narrative is None:
            return jsonify({'error': 'AI failed to generate narrative.'}), 500

        return jsonify({'success': True, 'narrative': narrative})

    except Exception as e:
        print(f"[AI Route] Error: {e}")
        return jsonify({'error': str(e)}), 500


@ai_bp.route('/api/ai/visualize', methods=['POST'])
def ai_visualize():
    """
    Generate an AI chosen visualization config from business metrics.
    Expects JSON body with the key business metrics from the dashboard.
    """
    try:
        status = get_model_status()
        if not status['ready']:
            if status['loading']:
                return jsonify({'error': 'AI model is still loading...', 'loading': True}), 202
            return jsonify({'error': 'AI model not ready yet.'}), 503

        data = request.get_json()
        if not data:
            return jsonify({'error': 'No metrics data provided'}), 400

        config = generate_ai_visualization(data)
        if config is None:
            return jsonify({'error': 'AI failed to generate visualization.'}), 500

        return jsonify({'success': True, 'config': config})

    except Exception as e:
        print(f"[AI Route] Error: {e}")
        return jsonify({'error': str(e)}), 500


@ai_bp.route('/api/ai/chat', methods=['POST'])
def ai_chat():
    """Handle interactive AI chat queries with context-aware responses."""
    try:
        status = get_model_status()
        if not status['ready']:
            if status['loading']:
                return jsonify({'error': 'AI model is still loading...', 'loading': True}), 202
            return jsonify({'error': 'AI model not ready yet.'}), 503

        data = request.get_json()
        if not data or 'query' not in data or 'context' not in data:
            return jsonify({'error': 'Missing query or context metrics'}), 400

        response = generate_ai_chat_response(data['query'], data['context'])
        if response is None:
            return jsonify({'error': 'AI failed to generate a response.'}), 500

        return jsonify({'success': True, 'response': response})

    except Exception as e:
        print(f"[AI Chat Route] Error: {e}")
        return jsonify({'error': str(e)}), 500
