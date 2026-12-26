import os
import re
import tempfile
from datetime import date, timedelta

import pytest

import database.db as db

# Importing app initialises and seeds the database, so redirect it first.
db.DB_PATH = os.path.join(tempfile.mkdtemp(), "import.db")

import app as app_module  # noqa: E402


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    app_module.app.config.update(TESTING=True)
    return app_module.app


def sign_in(client, email="demo@spendly.com", password="demo123"):
    return client.post("/login", data={"email": email, "password": password})


def new_user(client):
    user_id = db.create_user("New Person", "new@example.com", "password123")
    sign_in(client, "new@example.com", "password123")
    return user_id


def add_expense(user_id, amount, day, category="Other", description=None):
    conn = db.get_db()
    with conn:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, day, description),
        )
    conn.close()


def page(client, url="/profile"):
    response = client.get(url)
    assert response.status_code == 200
    return response.get_data(as_text=True)


def stats(html):
    """Return the all-time total, month total and count as shown."""
    return re.findall(r'class="profile-value">([^<]*)<', html)


def test_signed_out_visitor_is_sent_to_login(client):
    response = client.get("/profile")
    assert response.status_code == 302
    assert response.location == "/login"


def test_login_lands_on_profile(client):
    response = sign_in(client)
    assert response.location == "/profile"
    html = page(client)
    assert "Demo User" in html
    assert "demo@spendly.com" in html
    assert re.search(r"Member since \d{4}-\d{2}-\d{2}", html)


def test_demo_totals_and_categories(client):
    sign_in(client)
    html = page(client)
    assert stats(html) == ["₹271.45", "₹271.45", "8"]

    breakdown = re.findall(
        r'<span>(\w+)</span>\s*<span class="profile-amount">([^<]*)</span>', html
    )
    assert breakdown[0] == ("Bills", "₹85.00 · 31.3%")
    assert dict(breakdown)["Food"] == "₹58.25 · 21.5%"


def recent_descriptions(html):
    body = html.split("<tbody>")[1].split("</tbody>")[0]
    return [re.findall(r"<td[^>]*>([^<]*)</td>", row)[2]
            for row in body.split("</tr>")[:-1]]


def test_recent_expenses_are_five_newest(client):
    user_id = new_user(client)
    # Inserted out of date order; "second" and "third" share a date.
    for day, label in [("2025-03-05", "third"), ("2025-03-01", "sixth"),
                       ("2025-03-09", "first"), ("2025-03-03", "fifth"),
                       ("2025-03-05", "second"), ("2025-03-04", "fourth")]:
        add_expense(user_id, 1, day, description=label)

    assert recent_descriptions(page(client)) == [
        "first", "second", "third", "fourth", "fifth"
    ]


def test_demo_recent_expenses_start_with_groceries(client):
    sign_in(client)
    descriptions = recent_descriptions(page(client))
    assert len(descriptions) == 5
    assert descriptions[0] == "Groceries"


def test_new_user_sees_empty_state_and_no_other_data(client):
    new_user(client)
    html = page(client, "/profile?user_id=1")
    assert stats(html) == ["₹0.00", "₹0.00", "0"]
    assert "No expenses yet." in html
    assert "Groceries" not in html
    assert "demo@spendly.com" not in html


def test_missing_description_shows_dash(client):
    add_expense(new_user(client), 5, date.today().isoformat())
    assert "<td>—</td>" in page(client)


def test_last_month_counts_only_in_all_time(client):
    user_id = new_user(client)
    last_month = date.today().replace(day=1) - timedelta(days=1)
    add_expense(user_id, 1000, last_month.isoformat())
    add_expense(user_id, 500, date.today().isoformat())
    assert stats(page(client)) == ["₹1,500.00", "₹500.00", "2"]


def test_december_rolls_over_to_january(client, monkeypatch):
    class December(date):
        @classmethod
        def today(cls):
            return cls(2025, 12, 15)

    monkeypatch.setattr(app_module, "date", December)
    user_id = new_user(client)
    for amount, day in [(1, "2025-11-30"), (2, "2025-12-01"),
                        (4, "2025-12-31"), (8, "2026-01-01")]:
        add_expense(user_id, amount, day)
    assert stats(page(client)) == ["₹15.00", "₹6.00", "4"]


def test_deleted_user_reaches_login_form(client):
    user_id = new_user(client)
    conn = db.get_db()
    with conn:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.close()

    response = client.get("/profile", follow_redirects=True)
    assert response.status_code == 200
    assert response.request.path == "/login"


def test_navbar_name_links_to_profile(client):
    sign_in(client)
    assert '<a href="/profile" class="nav-user">Demo User</a>' in page(client, "/")
