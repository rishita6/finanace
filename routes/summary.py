from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt
from sqlalchemy import func
from extension import db
from models import Record
from utils.permissions import require_role

summary_bp = Blueprint("summary", __name__, url_prefix="/dashboard")


def _active_records():
    return Record.query.filter(Record.deleted_at.is_(None))


@summary_bp.route("/summary", methods=["GET"])
@require_role("admin", "analyst", "viewer")
def get_summary():
    role = get_jwt().get("role")

    rows = db.session.query(
        Record.type,
        func.sum(Record.amount).label("total")
    ).filter(Record.deleted_at.is_(None)).group_by(Record.type).all()

    totals = {row.type: round(row.total or 0, 2) for row in rows}
    income = totals.get("income", 0)
    expense = totals.get("expense", 0)
    balance = round(income - expense, 2)

    cat_rows = db.session.query(
        Record.category,
        Record.type,
        func.sum(Record.amount).label("total")
    ).filter(Record.deleted_at.is_(None)).group_by(Record.category, Record.type).all()

    category_totals = {}
    for row in cat_rows:
        if row.category not in category_totals:
            category_totals[row.category] = {"income": 0, "expense": 0}
        category_totals[row.category][row.type] = round(row.total or 0, 2)

    base = {
        "net_balance": balance,
        "total_income": income,
        "total_expense": expense,
        "category_totals": category_totals,
    }

    if role == "viewer":
        return jsonify({"success": True, "data": base})

    top_expenses = sorted(
        [{"category": k, "amount": v["expense"]} for k, v in category_totals.items() if v["expense"] > 0],
        key=lambda x: x["amount"],
        reverse=True
    )[:5]

    savings_rate = round((balance / income * 100), 1) if income > 0 else 0

    extended = {
        **base,
        "top_expenses": top_expenses,
        "savings_rate": savings_rate,
    }

    return jsonify({"success": True, "data": extended})


@summary_bp.route("/trends", methods=["GET"])
@require_role("admin", "analyst", "viewer")
def get_trends():
    period = request.args.get("period", "monthly")

    if period == "monthly":
        fmt = "%Y-%m"
        label = "month"
    elif period == "weekly":
        fmt = "%Y-W%W"
        label = "week"
    else:
        return jsonify({"success": False, "error": "period must be 'monthly' or 'weekly'"}), 400

    rows = db.session.query(
        func.strftime(fmt, Record.date).label("period"),
        Record.type,
        func.sum(Record.amount).label("total")
    ).filter(Record.deleted_at.is_(None)).group_by("period", Record.type).order_by("period").all()

    result = {}
    for row in rows:
        p = row.period
        if p not in result:
            result[p] = {"income": 0, "expense": 0, "net": 0}
        result[p][row.type] = round(row.total or 0, 2)

    for p in result:
        result[p]["net"] = round(result[p]["income"] - result[p]["expense"], 2)

    return jsonify({
        "success": True,
        "period": label,
        "data": result
    })


@summary_bp.route("/insights", methods=["GET"])
@require_role("admin", "analyst")
def get_insights():
    expense_rows = db.session.query(
        Record.category,
        func.sum(Record.amount).label("total")
    ).filter(
        Record.deleted_at.is_(None),
        Record.type == "expense"
    ).group_by(Record.category).order_by(func.sum(Record.amount).desc()).all()

    monthly_rows = db.session.query(
        func.strftime("%Y-%m", Record.date).label("month"),
        func.sum(Record.amount).label("total")
    ).filter(
        Record.deleted_at.is_(None),
        Record.type == "expense"
    ).group_by("month").all()

    avg_monthly_expense = 0
    if monthly_rows:
        avg_monthly_expense = round(sum(r.total for r in monthly_rows) / len(monthly_rows), 2)

    top_category = expense_rows[0].category if expense_rows else None

    return jsonify({
        "success": True,
        "data": {
            "top_expense_category": top_category,
            "avg_monthly_expense": avg_monthly_expense,
            "expense_by_category": [{"category": r.category, "total": round(r.total, 2)} for r in expense_rows],
        }
    })


@summary_bp.route("/recent", methods=["GET"])
@require_role("admin", "analyst", "viewer")
def get_recent():
    try:
        limit = min(50, max(1, int(request.args.get("limit", 10))))
    except ValueError:
        return jsonify({"success": False, "error": "limit must be a number"}), 400

    records = _active_records().order_by(Record.date.desc(), Record.id.desc()).limit(limit).all()

    return jsonify({
        "success": True,
        "data": [r.to_dict() for r in records]
    })
