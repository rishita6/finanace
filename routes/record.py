
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from extension import db
from models import Record
from utils.permissions import require_role
from datetime import datetime, timezone

record_bp = Blueprint("record", __name__, url_prefix="/records")


def _error(msg, code=400):
    return jsonify({"success": False, "error": msg}), code


def _validate_record_fields(data):
    """
    Shared validation for create and update.
    Returns (cleaned_data, error_response) - one of them will be None.
    """
    errors = {}

    amount = data.get("amount")
    try:
        amount = float(amount)
        if amount <= 0:
            errors["amount"] = "Amount must be a positive number"
    except (TypeError, ValueError):
        errors["amount"] = "Amount is required and must be a number"

    rec_type = data.get("type", "").strip()
    if rec_type not in ("income", "expense"):
        errors["type"] = "Type must be 'income' or 'expense'"

    category = data.get("category", "").strip()
    if not category:
        errors["category"] = "Category is required"

    date_str = data.get("date", "").strip()
    if not date_str:
        errors["date"] = "Date is required (YYYY-MM-DD)"
    else:
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            errors["date"] = "Date must be in YYYY-MM-DD format"

    if errors:
        return None, jsonify({"success": False, "errors": errors}), 400

    return {
        "amount":   amount,
        "type":     rec_type,
        "category": category,
        "date":     date_str,
        "notes":    data.get("notes", "").strip()
    }, None, None


# GET /records  (viewer, analyst, admin) 
@record_bp.route("", methods=["GET"])
@require_role("admin", "analyst", "viewer")
def get_records():
    """
    Returns paginated list of records.
    Supports filtering by: type, category, from date, to date.
    """
    # Start with only non-deleted records
    query = Record.query.filter(Record.deleted_at.is_(None))

    # Apply optional filters from query params
    if request.args.get("type"):
        t = request.args.get("type")
        if t not in ("income", "expense"):
            return _error("type must be 'income' or 'expense'")
        query = query.filter_by(type=t)

    if request.args.get("category"):
        query = query.filter_by(category=request.args.get("category"))

    # Date range filters
    if request.args.get("from"):
        query = query.filter(Record.date >= request.args.get("from"))

    if request.args.get("to"):
        query = query.filter(Record.date <= request.args.get("to"))

    # Pagination - default 20 per page, max 100
    try:
        page  = max(1, int(request.args.get("page", 1)))
        limit = min(100, max(1, int(request.args.get("limit", 20))))
    except ValueError:
        return _error("page and limit must be integers")

    total   = query.count()
    records = query.order_by(Record.date.desc()).offset((page - 1) * limit).limit(limit).all()

    return jsonify({
        "success": True,
        "data": [r.to_dict() for r in records],
        "pagination": {
            "page":        page,
            "limit":       limit,
            "total":       total,
            "total_pages": max(1, (total + limit - 1) // limit),
        }
    })


# GET /records/<id>  (viewer, analyst, admin
@record_bp.route("/<int:record_id>", methods=["GET"])
@require_role("admin", "analyst", "viewer")
def get_record(record_id):
    record = Record.query.filter_by(id=record_id).filter(Record.deleted_at.is_(None)).first()
    if not record:
        return _error("Record not found", 404)
    return jsonify({"success": True, "data": record.to_dict()})


# POST /records  (analyst, admin) 
@record_bp.route("", methods=["POST"])
@require_role("admin", "analyst")
def create_record():
    """
    Analyst and admin can create records.
    Viewer is blocked at the role check level.
    """
    data = request.get_json(silent=True) or {}

    cleaned, err, code = _validate_record_fields(data)
    if err:
        return err, code

    # Tag who created this record
    user_id = int(get_jwt_identity())

    record = Record(
        amount=cleaned["amount"],
        type=cleaned["type"],
        category=cleaned["category"],
        date=cleaned["date"],
        notes=cleaned["notes"],
        user_id=user_id,
    )

    db.session.add(record)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Record created",
        "data": record.to_dict()
    }), 201


# PATCH /records/<id>  (analyst, admin)
@record_bp.route("/<int:record_id>", methods=["PATCH"])
@require_role("admin", "analyst")
def update_record(record_id):
    """
    Analyst and admin can edit existing records.
    Only the fields included in the request body are updated.
    """
    record = Record.query.filter_by(id=record_id).filter(Record.deleted_at.is_(None)).first()
    if not record:
        return _error("Record not found", 404)

    data = request.get_json(silent=True) or {}

    # Update only the fields that were sent
    if "amount" in data:
        try:
            amt = float(data["amount"])
            if amt <= 0:
                raise ValueError
            record.amount = amt
        except (ValueError, TypeError):
            return _error("Amount must be a positive number")

    if "type" in data:
        if data["type"] not in ("income", "expense"):
            return _error("Type must be 'income' or 'expense'")
        record.type = data["type"]

    if "category" in data:
        if not data["category"].strip():
            return _error("Category cannot be empty")
        record.category = data["category"].strip()

    if "date" in data:
        try:
            datetime.strptime(data["date"], "%Y-%m-%d")
            record.date = data["date"]
        except ValueError:
            return _error("Date must be in YYYY-MM-DD format")

    if "notes" in data:
        record.notes = data["notes"]

    db.session.commit()
    return jsonify({"success": True, "message": "Record updated", "data": record.to_dict()})


# DELETE /records/<id>  (admin only - soft delete) 
@record_bp.route("/<int:record_id>", methods=["DELETE"])
@require_role("admin")
def delete_record(record_id):
    """
    Only admin can delete records.
    We use soft delete (set deleted_at) to preserve financial history.
    The record stays in the DB but is excluded from all queries.
    """
    record = Record.query.filter_by(id=record_id).filter(Record.deleted_at.is_(None)).first()
    if not record:
        return _error("Record not found", 404)

    record.deleted_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify({"success": True, "message": "Record deleted"})