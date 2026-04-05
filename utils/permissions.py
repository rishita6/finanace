from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def require_role(*allowed_roles):
    """
    Decorator that:
    1. Verifies a valid JWT token is present
    2. Checks that the token's role claim matches the allowed roles
    3. Returns 401 if no/invalid token, 403 if wrong role

    Usage:
        @require_role("admin")
        @require_role("admin", "analyst")
        @require_role("admin", "analyst", "viewer")
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            # This raises 401 automatically if token is missing or invalid
            verify_jwt_in_request()

            # Read the role we embedded into the JWT at login time
            claims = get_jwt()
            user_role = claims.get("role")

            if user_role not in allowed_roles:
                return jsonify({
                    "success": False,
                    "error": f"Access denied. Requires: {' or '.join(allowed_roles)}. Your role: {user_role}"
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator