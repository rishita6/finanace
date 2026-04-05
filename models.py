# Defines the database tables using SQLAlchemy ORM.
# Two tables: users and records.

from extension import db
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = "users"

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    password   = db.Column(db.String(256), nullable=False)

    # Role controls what the user can do:
    role       = db.Column(db.String(20), nullable=False, default="viewer")

    # Status lets admin deactivate a user without deleting them
    status     = db.Column(db.String(20), nullable=False, default="active")

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # One user can have many records
    records = db.relationship("Record", backref="owner", lazy=True)

    def set_password(self, raw_password):
        # Hash the password before storing - never store plain text
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password, raw_password)

    def to_dict(self):
        return {
            "id":         self.id,
            "name":       self.name,
            "email":      self.email,
            "role":       self.role,
            "status":     self.status,
            "created_at": self.created_at.isoformat(),
        }


class Record(db.Model):
    __tablename__ = "records"

    id       = db.Column(db.Integer, primary_key=True)
    amount   = db.Column(db.Float, nullable=False)
    type     = db.Column(db.String(20), nullable=False)    # income | expense
    category = db.Column(db.String(100), nullable=False)
    date     = db.Column(db.String(20), nullable=False)    # stored as YYYY-MM-DD string
    notes    = db.Column(db.String(500), nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Soft delete: instead of removing the row, we set this timestamp.
    # This preserves history, which matters for financial data.
    deleted_at = db.Column(db.DateTime, nullable=True)

    # Track who created the record
    user_id    = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    def to_dict(self):
        return {
            "id":       self.id,
            "amount":   self.amount,
            "type":     self.type,
            "category": self.category,
            "date":     self.date,
            "notes":    self.notes,
            "user_id":  self.user_id,
        }