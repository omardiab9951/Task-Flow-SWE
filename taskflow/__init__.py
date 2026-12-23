
import os
from datetime import timedelta

from flask import Flask, jsonify, request, redirect, session
from flask_wtf.csrf import CSRFError, CSRFProtect


csrf = CSRFProtect()


def create_app(config_object=None):
    app = Flask(__name__)

    # Application configuration
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        SESSION_REFRESH_EACH_REQUEST=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,
    )

    # Load custom configuration
    if config_object is not None:
        app.config.from_object(config_object)

    # Validate SECRET_KEY
    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(
            "SECRET_KEY is not configured. "
            "Set it in the environment or project configuration."
        )

    # Initialize CSRF protection
    csrf.init_app(app)
    from database.db import init_db
    init_db()

    # Error handlers
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "error": "CSRF token validation failed.",
                "fields": {}
            }), 400

        return "CSRF token validation failed.", 400

    @app.errorhandler(404)
    def handle_not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "error": "Resource not found.",
                "fields": {}
            }), 404

        return error

    @app.errorhandler(500)
    def handle_internal_error(error):
        if request.path.startswith("/api/"):
            return jsonify({
                "error": "Internal server error.",
                "fields": {}
            }), 500

        return error

    # Register application blueprints
# Register backend blueprints
    from .auth import auth_bp
    from .tasks import tasks_bp
    from .categories import categories_bp
    from .calendar import calendar_bp
    from .profile import profile_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(profile_bp)

    @app.route('/')
    def home():
        return redirect('/dashboard' if session.get('user_id') else '/login')
    
    return app
