# Handles user registration and login.
# Login returns a JWT token that the frontend stores and sends with every request.

from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token
from extension import db
from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _error(msg, code=400):
    """Helper to return a consistent error response."""
    return jsonify({"success": False, "error": msg}), code


#POST /auth/register 
@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Public endpoint - anyone can register.
    New accounts default to 'viewer' role for security.
    Admin can upgrade the role later from the user management panel.
    """
    data = request.get_json(silent=True) or {}

    name     = data.get("name", "").strip()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    # Basic input validation
    if not name:
        return _error("Name is required")
    if not email or "@" not in email:
        return _error("Valid email is required")
    if len(password) < 6:
        return _error("Password must be at least 6 characters")

    # Check if email is already taken
    if User.query.filter_by(email=email).first():
        return _error("An account with this email already exists", 409)

    # All self-registered users start as viewers
    # Only admin can assign analyst or admin roles
    user = User(name=name, email=email, role="viewer")
    user.set_password(password)

    db.session.add(user)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Account created! You can now log in.",
        "user": user.to_dict()
    }), 201


# POST /auth/login
@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Validates credentials and returns a JWT token.
    The token contains the user's id, name, and role.
    Role is embedded in the token so routes don't need an extra DB call to check it.
    """
    data = request.get_json(silent=True) or {}

    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return _error("Email and password are required")

    user = User.query.filter_by(email=email).first()

   
    if not user or not user.check_password(password):
        return _error("Invalid email or password", 401)

    if user.status != "active":
        return _error("Your account has been deactivated. Contact an admin.", 403)

   
    token = create_access_token(
        identity=str(user.id),
        additional_claims={
            "role": user.role,
            "name": user.name
        }
    )

    return jsonify({
        "success": True,
        "token":   token,
        "user":    user.to_dict()
    })