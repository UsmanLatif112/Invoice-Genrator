import os
from flask import Flask
from models import init_db
from login import login_bp
from companies import companies_bp
from invoice import invoice_bp

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')


def create_app():
    app = Flask(__name__)
    app.secret_key = 'change_this_to_a_secure_random_value'  # change in production

    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB

    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    init_db()

    # Blueprints
    app.register_blueprint(login_bp)
    app.register_blueprint(companies_bp)
    app.register_blueprint(invoice_bp)

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
