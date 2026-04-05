# app.py
# Main application entry point.
# Uses an app factory pattern (create_app) so that the app
# can be imported cleanly by seed.py and tests.

from flask import Flask, send_from_directory, jsonify
from extension import db, jwt


def create_app():
    app = Flask(__name__)

    # ── Config ──────────────────────────────────────────────────────────────
    app.config["SQLALCHEMY_DATABASE_URI"]        = "sqlite:///database.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # Secret key used to sign JWTs - change this in production!
    app.config["JWT_SECRET_KEY"]           = "zoryvn-finance-secret-key-2024"
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = 86400  # token valid for 24 hours

    # ── Initialize extensions ────────────────────────────────────────────────
    db.init_app(app)
    jwt.init_app(app)

    # ── JWT error handlers ───────────────────────────────────────────────────
    # These give clean JSON responses instead of Flask's default HTML errors

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return jsonify({"success": False, "error": "Login required. Please provide a valid token."}), 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"success": False, "error": "Session expired. Please log in again."}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return jsonify({"success": False, "error": "Invalid token."}), 422

    # ── Register blueprints (route groups) ───────────────────────────────────
    from routes.auth    import auth_bp
    from routes.user_r  import user_bp
    from routes.record  import record_bp
    from routes.summary import summary_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(record_bp)
    app.register_blueprint(summary_bp)

    # ── Frontend pages ───────────────────────────────────────────────────────
    @app.route("/")
    def home():
        return send_from_directory(".", "index.html")

    @app.route("/login")
    def login_page():
        return send_from_directory(".", "login.html")

    @app.route("/register")
    def register_page():
        return send_from_directory(".", "register.html")

    return app


# Create the app instance (used by seed.py and when running directly)
app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)