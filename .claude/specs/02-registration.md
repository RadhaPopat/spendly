# Spec: Registration

## Overview
Make the existing registration page functional. Today `GET /register` renders a
form that posts to `/register`, but no route accepts the POST. This step
validates the submitted details, stores a new user with a hashed password, and
sends them to the sign-in page. It is the first authentication feature, and
later steps (login/logout, profile, expenses) need real user accounts.

## Depends on
- Step 1: Database setup (`users` table, `get_db()`, `init_db()`)

## Routes
- `GET /register` — render the registration form (existing) — public
- `POST /register` — validate input, create the user, redirect to sign in — public

`POST /login` is out of scope. After this step the sign-in form still does not
submit successfully.

## Database changes
No database changes. The `users` table in `database/db.py` already has `name`,
`email` (`UNIQUE NOT NULL`), `password_hash` and `created_at`.

Add one helper to `database/db.py`:
- `create_user(name, email, password)` — hashes the password, inserts the row and
  returns the new user id. Returns `None` if the email is already registered
  (catch `sqlite3.IntegrityError`, so there is no separate check-then-insert).
  Closes its connection, following the pattern in `init_db()`.

## Behaviour
- Trim whitespace from `name` and `email`; store `email` in lowercase. Do not
  trim the password.
- Validate on the server, not only with HTML attributes:

| Condition | Error message |
|---|---|
| Any field empty | All fields are required. |
| Email not shaped like `local@domain` | Enter a valid email address. |
| Password shorter than 8 characters | Password must be at least 8 characters. |
| Email already registered | An account with that email already exists. |

- On error, re-render `register.html` with `error`, keeping the entered name and
  email. Never put the password back into the page.
- On success, redirect to `url_for("login", registered=1)`, and the sign-in page
  shows "Account created. Please sign in." This avoids sessions and `SECRET_KEY`,
  which this step does not need.

## Templates
- **Create:** none
- **Modify:**
  - `templates/register.html` — form `action` uses `url_for('register')`;
    repopulate `name` and `email`; add `minlength="8"` to the password input
  - `templates/login.html` — show the success message when `registered` is set;
    form `action` uses `url_for('login')`

## Files to change
- `app.py`
- `database/db.py`
- `templates/register.html`
- `templates/login.html`
- `static/css/style.css` — add `.auth-success` using `--accent` and `--accent-light`

## Files to create
None.

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only
- Passwords hashed with werkzeug
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- DB logic stays in `database/db.py`; routes go in `app.py`
- Internal links and form actions use `url_for()`
- Do not implement any stub route (`/logout`, `/profile`, `/expenses/...`)
- Do not log the user in automatically

## Definition of done
- [ ] `GET /register` loads without errors
- [ ] Submitting a valid new name, email and password redirects to the sign-in
      page, which shows the success message
- [ ] The new row in `users` has a hashed `password_hash`, not the plain password
- [ ] Registering `demo@spendly.com` shows the duplicate-email error and adds no row
- [ ] The same email in different capitals or with surrounding spaces is also
      rejected as a duplicate
- [ ] A 7-character password is rejected by the server, even with the HTML
      `minlength` removed in dev tools
- [ ] Whitespace-only name is rejected
- [ ] After an error, name and email stay filled in and password is empty
- [ ] App starts and runs on port 5001 with no errors
