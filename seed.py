# seed.py
# Populates the database with test users and sample financial records.
# Run once before starting the app: python seed.py
#
# Creates:
#   admin@demo.com   / admin123   (role: admin)
#   analyst@demo.com / analyst123 (role: analyst)
#   viewer@demo.com  / viewer123  (role: viewer)

from app import app
from extension import db
from models import User, Record

USERS = [
    {"name": "Alice Admin",  "email": "admin@demo.com",   "password": "admin123",   "role": "admin"},
    {"name": "Bob Analyst",  "email": "analyst@demo.com", "password": "analyst123", "role": "analyst"},
    {"name": "Carol Viewer", "email": "viewer@demo.com",  "password": "viewer123",  "role": "viewer"},
]

RECORDS = [
    {"amount": 5000,  "type": "income",  "category": "Salary",       "date": "2024-01-05", "notes": "January salary"},
    {"amount": 1200,  "type": "expense", "category": "Rent",          "date": "2024-01-10", "notes": "Monthly rent"},
    {"amount": 300,   "type": "expense", "category": "Groceries",     "date": "2024-01-15", "notes": "Weekly groceries"},
    {"amount": 800,   "type": "income",  "category": "Freelance",     "date": "2024-02-03", "notes": "Web project"},
    {"amount": 150,   "type": "expense", "category": "Utilities",     "date": "2024-02-08", "notes": "Electricity"},
    {"amount": 5000,  "type": "income",  "category": "Salary",        "date": "2024-02-05", "notes": "February salary"},
    {"amount": 500,   "type": "expense", "category": "Travel",        "date": "2024-02-20", "notes": "Flight tickets"},
    {"amount": 5000,  "type": "income",  "category": "Salary",        "date": "2024-03-05", "notes": "March salary"},
    {"amount": 1200,  "type": "expense", "category": "Rent",          "date": "2024-03-10", "notes": "Monthly rent"},
    {"amount": 2000,  "type": "income",  "category": "Investment",    "date": "2024-03-25", "notes": "Dividend payout"},
    {"amount": 90,    "type": "expense", "category": "Subscriptions", "date": "2024-03-28", "notes": "SaaS tools"},
    {"amount": 400,   "type": "expense", "category": "Food",          "date": "2024-03-15", "notes": "Dining out"},
    {"amount": 5000,  "type": "income",  "category": "Salary",        "date": "2024-04-05", "notes": "April salary"},
    {"amount": 250,   "type": "expense", "category": "Food",          "date": "2024-04-10", "notes": "Groceries"},
    {"amount": 1200,  "type": "expense", "category": "Rent",          "date": "2024-04-10", "notes": "Monthly rent"},
]


def seed():
    with app.app_context():
        # Drop and recreate all tables (fresh start)
        db.drop_all()
        db.create_all()

        admin_user = None
        for u_data in USERS:
            user = User(name=u_data["name"], email=u_data["email"], role=u_data["role"])
            user.set_password(u_data["password"])
            db.session.add(user)
            if u_data["role"] == "admin":
                admin_user = user

        # Flush to get IDs before we reference admin_user.id
        db.session.flush()

        for r_data in RECORDS:
            record = Record(
                amount=r_data["amount"],
                type=r_data["type"],
                category=r_data["category"],
                date=r_data["date"],
                notes=r_data["notes"],
                user_id=admin_user.id,
            )
            db.session.add(record)

        db.session.commit()

        print("Database seeded successfully!")
        print()
        print("Test accounts:")
        for u in USERS:
            print(f"  {u['role']:8s}  {u['email']:25s}  password: {u['password']}")


if __name__ == "__main__":
    seed()