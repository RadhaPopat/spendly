# Spec: Profile Page Design

## Overview
Give signed-in users a profile page that shows who they are and how they have
been spending. `/profile` is still a stub. This step replaces it with a read-only
page built from the user's own data: account details, spending totals, a category
breakdown and recent expenses. It is also the first page that requires sign-in,
and it becomes the page users land on after signing in.

## Depends on
- Step 1: Database setup (`users` and `expenses` tables, `get_db()`)
- Step 2: Registration (`create_user()`)
- Step 3: Login and logout (`session["user_id"]`, navbar user name)

## Routes
- `GET /profile` — render the profile page (replaces the stub) — logged-in

No other new routes. `POST /login` now redirects to `/profile` on success. This
replaces the Step 3 behaviour and checklist item that redirect to `/`.

## Database changes
No database changes to the schema.

Add these helpers to `database/db.py`, using parameterised queries and closing
the connection, as the existing helpers do:
- `get_user_by_id(user_id)` — returns `id`, `name`, `email` and `member_since`
  (`date(created_at, 'localtime')`), or `None`. Never returns `password_hash`.
- `get_expense_summary(user_id, month_start, next_month_start)` — returns
  `total`, `count` and `month_total`; the totals are `0` when there are no
  expenses.
- `get_category_totals(user_id)` — returns `category` and `total` for all time,
  ordered by `total` descending, then `category`.
- `get_recent_expenses(user_id, limit=5)` — returns `id`, `amount`, `category`,
  `date` and `description`, ordered by `date` descending, then `id` descending.

## Behaviour
### Access
- Add a `login_required` decorator to `app.py` (using `functools.wraps`) and
  apply it to `/profile` only. A visitor who is not signed in is redirected to
  `/login`.
- Take the user id from `session["user_id"]` only, never from the URL or query
  string.
- If `get_user_by_id()` returns `None`, call `session.clear()` and redirect to
  `/login`. Without the clear, `/login` would send the visitor back to `/`.

### Page content
- **User card:** name, email and member-since date.
- **Stats:** all-time total, this month's total and number of expenses.
- **Category breakdown (all time):** for each category with expenses, the amount,
  its percentage of the total (one decimal) and a `<progress>` bar.
- **Recent expenses:** the five newest, showing date, category, description and
  amount. A missing description shows "—".
- **Empty state:** with no expenses, keep the user card and show zero stats.
  Replace the breakdown and the recent list with "No expenses yet.". Do not
  divide by zero.
- No add, edit or delete links; those routes are later steps.

### Formatting and dates
- Amounts use `₹`, as the landing page does, formatted `{:,.2f}`.
- Dates display in `YYYY-MM-DD` form.
- Work out the month boundaries in Python from `date.today()`, including the
  December to January rollover, and filter with `date >= month_start` and
  `date < next_month_start`.

### Layout
- Use cards, with page-prefixed class names (`.profile-*`).
- Right-align amounts and use `font-variant-numeric: tabular-nums`.
- At 600px and below, cards stack in one column. A wide table scrolls inside its
  card, not the whole page.

## Templates
- **Create:** `templates/profile.html` — extends `base.html` and links
  `css/profile.css` in `{% block head %}` with `url_for()`
- **Modify:** `templates/base.html` — the signed-in name in the navbar becomes a
  link to `url_for('profile')`, keeping the `nav-user` class

## Files to change
- `app.py`
- `database/db.py`
- `templates/base.html`
- `static/css/style.css` — keep the name link's appearance, and keep it visible
  on small screens. Add `.nav-links a.nav-user { color: var(--ink); }`, because
  `.nav-links a` would otherwise mute the colour. Also add `.nav-links a.nav-user { display: inline-block; }` inside
  the 600px media query, **after** the rule that hides `.nav-links a`. Both
  selectors have equal specificity, so the order matters.

## Files to create
- `templates/profile.html`
- `static/css/profile.css`

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- DB logic stays in `database/db.py`; routes go in `app.py`
- Internal links use `url_for()`
- No inline `<style>` tags or `style` attributes
- Vanilla JS only; this page needs none
- Do not implement other stub routes (`/expenses/...`)

## Out of scope
- Editing the profile or changing the password
- Date filters and pagination
- Adding, editing or deleting expenses

## Definition of done
Checks that mention demo totals assume a freshly seeded database (delete
`expense_tracker.db` and restart) in the current month.

- [ ] Visiting `/profile` when not signed in redirects to `/login`
- [ ] Signing in with `demo@spendly.com` / `demo123` lands on `/profile`, showing
      "Demo User", the email and a member-since date
- [ ] The all-time and this-month totals are both ₹271.45, and the count is 8
- [ ] Bills is first in the breakdown (₹85.00, 31.3%), and Food totals ₹58.25
- [ ] Five expenses show, newest first, starting with "Groceries"
- [ ] A newly registered user sees ₹0.00 totals and "No expenses yet."
- [ ] That new user sees none of the demo user's expenses
- [ ] An expense dated last month, inserted with SQL after the checks above,
      counts in the all-time total but not in this month's total
- [ ] Deleting a signed-in new user's row, then reloading `/profile`, shows the
      sign-in form with no redirect loop
- [ ] Clicking the name in the navbar opens `/profile`
- [ ] At 375px wide, the name link is visible and the page does not scroll
      sideways
- [ ] App starts and runs on port 5001 with no errors
