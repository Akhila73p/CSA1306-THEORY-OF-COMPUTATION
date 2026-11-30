import os
from flask import Flask, session, jsonify, send_from_directory, request
from config import Config
from database.db import get_db

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)

# Attach database connector to app
app.get_db = lambda: get_db(app.config)

# Import and register route blueprints
from routes.auth import auth_bp
from routes.orders import orders_bp
from routes.products import products_bp
from routes.analytics import analytics_bp
from routes.workflow import workflow_bp
from routes.profile import profile_bp

app.register_blueprint(auth_bp)
app.register_blueprint(orders_bp)
app.register_blueprint(products_bp)
app.register_blueprint(analytics_bp)
app.register_blueprint(workflow_bp)
app.register_blueprint(profile_bp)

@app.after_request
def add_cors_headers(response):
    origin = request.headers.get('Origin')
    if origin:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    return response

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy',
        'application': 'OrderFlow',
        'system': 'Intelligent E-Commerce Order Management & Workflow Validation System Using Finite Automata',
        'automata_engine': 'Deterministic Finite Automaton (DFA) Active'
    }), 200

# Route to serve templates directly
@app.route('/templates/<path:filename>')
def serve_template_direct(filename):
    return send_from_directory(app.template_folder, filename)

# General file/page serving
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    if not path or path == 'index' or path == 'index.html':
        return send_from_directory(app.template_folder, 'index.html')

    # If file exists in templates directly
    if os.path.exists(os.path.join(app.template_folder, path)):
        return send_from_directory(app.template_folder, path)

    # If path without .html exists in templates
    html_path = path + '.html'
    if os.path.exists(os.path.join(app.template_folder, html_path)):
        return send_from_directory(app.template_folder, html_path)

    # If static file requested without /static prefix
    if os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)

    # Fallback to index.html
    return send_from_directory(app.template_folder, 'index.html')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"🚀 OrderFlow Server running on http://127.0.0.1:{port}")
    app.run(debug=True, host='0.0.0.0', port=port)
