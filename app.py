"""
app.py
======
Application factory + entry point for the AI-Powered Emotion Detection System.

Run locally:
    python app.py
Run with Gunicorn (production):
    gunicorn "app:create_app()" -b 0.0.0.0:8000 --workers 3

The factory wires up config, extensions, blueprints, error handlers, the
database (auto-created on first run) and the default admin account.
"""

import os

# Use the Keras 2 compatibility layer (loads the pre-trained FER2013 model).
# Must be set before any TensorFlow import anywhere in the process.
os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

from flask import Flask, render_template, jsonify, request
from werkzeug.exceptions import HTTPException

from config import get_config
from extensions import db, login_manager, csrf


def create_app(config_object=None):
    app = Flask(__name__)
    app.config.from_object(config_object or get_config())

    # Make sure runtime folders exist.
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(os.path.dirname(app.config["MODEL_PATH"]), exist_ok=True)
    os.makedirs(
        os.path.join(os.path.dirname(__file__), "database"), exist_ok=True
    )

    # --- Init extensions ---
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import models so SQLAlchemy is aware of them before create_all().
    from db_models import User  # noqa: F401

    # --- Register blueprints ---
    from routes.auth import auth_bp
    from routes.detection import detection_bp
    from routes.dashboard import dashboard_bp
    from routes.admin import admin_bp
    from routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(detection_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    # REST API uses JWT/JSON, not form CSRF tokens.
    csrf.exempt(api_bp)

    # --- Template globals ---
    from ai_engine import EMOTION_LABELS, EMOTION_EMOJI

    @app.context_processor
    def inject_globals():
        from datetime import datetime

        return {
            "EMOTION_LABELS": EMOTION_LABELS,
            "EMOTION_EMOJI": EMOTION_EMOJI,
            "current_year": datetime.utcnow().year,
            "app_name": "EmotionAI",
        }

    # --- Error handlers ---
    @app.errorhandler(404)
    def not_found(_e):
        if request.path.startswith("/api"):
            return jsonify(error="Not found"), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(_e):
        if request.path.startswith("/api"):
            return jsonify(error="Forbidden"), 403
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(_e):
        db.session.rollback()
        if request.path.startswith("/api"):
            return jsonify(error="Internal server error"), 500
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def too_large(_e):
        return render_template("errors/500.html", message="File too large (max 16MB)."), 413

    @app.errorhandler(HTTPException)
    def handle_http_exc(e):
        if request.path.startswith("/api"):
            return jsonify(error=e.description), e.code
        return e

    # --- First-run bootstrap: create tables + seed admin ---
    with app.app_context():
        db.create_all()
        _seed_admin(app)

    # Pre-warm the CNN model in the background so the first detection request
    # doesn't pay TensorFlow's cold-load cost (~30-60s) inline.
    _prewarm_model(app)

    return app


def _prewarm_model(app):
    """
    Load the emotion model on the MAIN thread at startup.

    TensorFlow's runtime must be initialised on the main thread on some
    platforms (notably macOS) — loading it inside a background thread or a
    web-server worker thread can hard-crash the process. Loading it here,
    synchronously, guarantees the model is ready before the server accepts
    requests, and that all later inference reuses the already-initialised
    runtime safely.
    """
    if app.config.get("TESTING"):
        return
    if not os.path.exists(app.config["MODEL_PATH"]):
        app.logger.info("Model not built yet; skipping pre-warm.")
        return
    try:
        from ai_engine import get_detector

        app.logger.info("Pre-warming emotion model (one-time, ~30-60s)...")
        get_detector(app)._ensure_model()
        app.logger.info("Emotion model pre-warmed and ready.")
    except Exception as exc:  # pragma: no cover - non-fatal
        app.logger.warning("Model pre-warm failed: %s", exc)


def _seed_admin(app):
    """Create the default admin account once if it doesn't exist."""
    from db_models import User

    email = app.config["ADMIN_EMAIL"]
    if User.query.filter_by(email=email).first() is None:
        admin = User(
            fullname=app.config["ADMIN_NAME"],
            email=email,
            role="admin",
        )
        admin.set_password(app.config["ADMIN_PASSWORD"])
        db.session.add(admin)
        db.session.commit()
        app.logger.info("Seeded default admin account: %s", email)


# Module-level app for Gunicorn / flask run.
app = create_app()


if __name__ == "__main__":
    # use_reloader=False: avoids the double-process reloader (which would load
    # the TensorFlow model twice and complicate process management). Restart
    # manually after code changes, or use `flask run` during active dev.
    # threaded=False keeps all requests (and therefore all TensorFlow inference)
    # on the main thread — the safest mode for the TF runtime on macOS. Fine for
    # single-user / demo use. In production, Gunicorn (process-based) is used
    # instead, where each worker loads the model on its own main thread.
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=app.config["DEBUG"],
        use_reloader=False,
        threaded=False,
    )
