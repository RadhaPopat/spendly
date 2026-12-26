import os
import sqlite3
from contextlib import closing
from datetime import date

from werkzeug.security import generate_password_hash

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, "expense_tracker.db")


def get_db():
    """Return a new connection. The caller is responsible for closing it."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create the tables if they don't exist. Safe to call repeatedly."""
    # closing() closes the connection; "conn" commits or rolls back.
    with closing(get_db()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at    TEXT DEFAULT (datetime('now'))
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
            """
        )


def create_user(name, email, password):
    """Insert a user and return its id, or None if the email is taken."""
    password_hash = generate_password_hash(password)
    try:
        with closing(get_db()) as conn, conn:
            cursor = conn.execute(
                "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                (name, email, password_hash),
            )
            return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None


def get_user_by_email(email):
    """Return the user row for this email, or None."""
    with closing(get_db()) as conn, conn:
        return conn.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()


def get_user_by_id(user_id):
    """Return the user's public details, or None."""
    with closing(get_db()) as conn, conn:
        return conn.execute(
            "SELECT id, name, email, "
            "date(created_at, 'localtime') AS member_since "
            "FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()


def get_expense_summary(user_id, month_start, next_month_start):
    """Return the user's all-time total, expense count and month total."""
    with closing(get_db()) as conn, conn:
        return conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total, "
            "COUNT(*) AS count, "
            "COALESCE(SUM(CASE WHEN date >= ? AND date < ? "
            "THEN amount END), 0) AS month_total "
            "FROM expenses WHERE user_id = ?",
            (month_start, next_month_start, user_id),
        ).fetchone()


def get_category_totals(user_id):
    """Return the user's all-time total per category, largest first."""
    with closing(get_db()) as conn, conn:
        return conn.execute(
            "SELECT category, SUM(amount) AS total FROM expenses "
            "WHERE user_id = ? GROUP BY category "
            "ORDER BY total DESC, category",
            (user_id,),
        ).fetchall()


def get_recent_expenses(user_id, limit=5):
    """Return the user's newest expenses."""
    with closing(get_db()) as conn, conn:
        return conn.execute(
            "SELECT id, amount, category, date, description FROM expenses "
            "WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()


def seed_db():
    """Insert a demo user and sample expenses, only if there are no users."""
    with closing(get_db()) as conn, conn:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return

        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        )
        user_id = cursor.lastrowid

        samples = [
            (12.50, "Food", "Lunch at cafe"),
            (3.20, "Transport", "Bus fare"),
            (85.00, "Bills", "Electricity bill"),
            (40.00, "Health", "Pharmacy"),
            (15.00, "Entertainment", "Movie ticket"),
            (60.00, "Shopping", "T-shirt"),
            (10.00, "Other", "Miscellaneous"),
            (45.75, "Food", "Groceries"),
        ]

        # Spread the dates from the 1st of this month up to today.
        today = date.today()
        last = len(samples) - 1
        expenses = []
        for i, (amount, category, description) in enumerate(samples):
            day = 1 + i * (today.day - 1) // last
            expense_date = today.replace(day=day).isoformat()
            expenses.append(
                (user_id, amount, category, expense_date, description)
            )

        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            expenses,
        )
