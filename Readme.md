# Finance Dashboard

A small **Flask** app with a built-in web UI for tracking income and expenses. Users sign in with **JWT** auth; **admin**, **analyst**, and **viewer** roles control who can edit data, run reports, and manage users.

**Stack:** Flask 3 · SQLAlchemy · SQLite · flask-jwt-extended · HTML/JS (Chart.js on the dashboard)

---

## Quick start

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

Open **http://localhost:5000** — use **http://localhost:5000/login** to sign in.  
The first run creates `database.db` when you start the app or seed.

---

## Demo accounts

| Role    | Email            | Password   |
|---------|------------------|------------|
| Admin   | admin@demo.com   | admin123   |
| Analyst | analyst@demo.com | analyst123 |
| Viewer  | viewer@demo.com  | viewer123  |

---

## What each role can do

| | Viewer | Analyst | Admin |
|---|:---:|:---:|:---:|
| View dashboard (totals, charts, recent activity) | ✓ | ✓ | ✓ |
| View / filter transactions | ✓ | ✓ | ✓ |
| Add / edit transactions | | ✓ | ✓ |
| Delete transactions | | | ✓ |
| Reports & insights pages | | ✓ | ✓ |
| User management | | | ✓ |

**Note:** Analysts and admins also get extra summary fields (e.g. savings rate, top expense categories). Viewers still see income, expense, balance, category breakdown, and trends on the dashboard.

---

## Project layout

```
app.py              # App factory, routes to HTML pages
models.py           # User, Record
extension.py        # db + JWT
seed.py             # Sample users and records
requirements.txt
routes/
  auth.py           # Login / register
  user_r.py         # Users (mostly admin)
  record.py         # Transactions CRUD
  summary.py        # Dashboard summary, trends, recent, insights
utils/
  permissions.py    # Role checks
index.html          # Main dashboard
login.html          # Login
Register.html       # Registration (if enabled in UI)
```

---

## API (short reference)

Protected routes need:

`Authorization: Bearer <token>`

| Area | Examples |
|------|----------|
| Auth | `POST /auth/login`, `POST /auth/register` |
| Records | `GET /records` (filters: `type`, `category`, `from`, `to`, `page`, `limit`) · `POST` / `PATCH` analyst+admin · `DELETE` admin only |
| Dashboard | `GET /dashboard/summary` · `GET /dashboard/trends?period=monthly` or `weekly` · `GET /dashboard/recent?limit=10` |
| Insights | `GET /dashboard/insights` (analyst, admin) |
| Users | `GET/POST/PATCH/DELETE /users` (admin; `GET /users/me` for profile) |

Successful responses use `{"success": true, "data": ...}`. Errors use `{"success": false, "error": "..."}`.

---

## Production notes

Change `JWT_SECRET_KEY` in `app.py` (or read it from an environment variable). Use a real database (e.g. PostgreSQL) instead of SQLite if you deploy this seriously.


## Design Decisions

- Used Flask for simplicity and clear API design
- Used SQLite for quick setup and relational data handling
- Implemented role-based access control at API level
- Avoided storing derived fields like balance to maintain consistency