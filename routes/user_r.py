from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from extension import db
from models import User
from utils.permissions import require_role

user_bp = Blueprint("user", __name__, url_prefix="/users")


def _error(msg, code=400):
    return jsonify({"success": False, "error": msg}), code


# GET /users/me  (any logged-in user)
@user_bp.route("/me", methods=["GET"])
@jwt_required()
def get_me():
    """Returns the currently logged-in user's profile."""
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return _error("User not found", 404)
    return jsonify({"success": True, "data": user.to_dict()})


#  GET /users  (admin only) 
@user_bp.route("", methods=["GET"])
@require_role("admin")
def get_users():
    """Returns all users. Admin use only."""
    users = User.query.all()
    return jsonify({
        "success": True,
        "data": [u.to_dict() for u in users]
    })


#  GET /users/<id>  (admin only)
@user_bp.route("/<int:user_id>", methods=["GET"])
@require_role("admin")
def get_user(user_id):
    user = User.query.get(user_id)
    if not user:
        return _error("User not found", 404)
    return jsonify({"success": True, "data": user.to_dict()})


#  POST /users  (admin only) 
@user_bp.route("", methods=["POST"])
@require_role("admin")
def create_user():
    """Admin can create users and assign any role directly."""
    data = request.get_json(silent=True) or {}

    name     = data.get("name", "").strip()
    email    = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role     = data.get("role", "viewer")

    if not name:
        return _error("Name is required")
    if not email or "@" not in email:
        return _error("Valid email is required")
    if len(password) < 6:
        return _error("Password must be at least 6 characters")
    if role not in ("admin", "analyst", "viewer"):
        return _error("Role must be admin, analyst, or viewer")

    if User.query.filter_by(email=email).first():
        return _error("Email already registered", 409)

    user = User(name=name, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "User created",
        "data": user.to_dict()
    }), 201


# PATCH /users/<id>  (admin only)
@user_bp.route("/<int:user_id>", methods=["PATCH"])
@require_role("admin")
def update_user(user_id):
    """
    Admin can update: name, role, status.
    Useful for promoting a viewer to analyst, or deactivating an account.
    """
    user = User.query.get(user_id)
    if not user:
        return _error("User not found", 404)

    data = request.get_json(silent=True) or {}

    if "role" in data:
        if data["role"] not in ("admin", "analyst", "viewer"):
            return _error("Role must be admin, analyst, or viewer")
        user.role = data["role"]

    if "status" in data:
        if data["status"] not in ("active", "inactive"):
            return _error("Status must be active or inactive")
        user.status = data["status"]

    if "name" in data and data["name"].strip():
        user.name = data["name"].strip()

    db.session.commit()
    return jsonify({"success": True, "message": "User updated", "data": user.to_dict()})


# DELETE /users/<id>  (admin only) 
@user_bp.route("/<int:user_id>", methods=["DELETE"])
@require_role("admin")
def delete_user(user_id):
    # Prevent admin from deleting their own account
    current_id = int(get_jwt_identity())
    if current_id == user_id:
        return _error("You cannot delete your own account", 400)

    user = User.query.get(user_id)
    if not user:
        return _error("User not found", 404)

    db.session.delete(user)
    db.session.commit()
    return jsonify({"success": True, "message": "User deleted"})