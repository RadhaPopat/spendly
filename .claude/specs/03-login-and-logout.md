# Spec: Login and Logout

## Overview
Let registered users sign in and out. The sign-in page already renders, but its
form posts to a route that does not accept `POST`, and `/logout` is still a stub.
This step checks the submitted credentials, keeps the user signed in with a Flask
session, and lets them sign out. The profile and expense steps that follow need
to know who the current user is.

## Depends on
- Step 1: Database setup (`users` table, `get_db()`)
- Step 2: Registration (`create_user()`, hashed passwords)

## Routes
- `GET /login` — render the sign-in form (existing); redirect to `/` if already
  signed in — public
- `POST /login` — check credentials, start a session, redirect to `/` — public
- `GET /logout` — clear the session, redirect to `/` (replaces the stub) —
  public, harmless when not signed in

`GET` and `POST /register` also redirect to `/` for a signed-in user.

## Database changes
No database changes to the schema.

Add one helper to `database/db.py`:
- `get_user_by_email(email)` — returns the row (`id`, `name`, `email`,
  `password_hash`) or `None`. Parameterised query, connection closed, same
  pattern as `create_user()`.

## Behaviour
- Trim and lowercase the email, as registration does. Do not trim the password.
- Verify the password with `werkzeug.security.check_password_hash`.
- Do not apply the 8-character minimum at sign-in: the demo password `demo123`
  has 7 characters.
- Empty email or password: "All fields are required."
- Unknown email or wrong password: "Invalid email or password." Both cases show
  the same message, so it does not reveal which emails are registered.
- On error, re-render `login.html` with the email filled in and the password
  empty.
- On success, call `session.clear()`, then store `user_id` and `user_name`.
- Redirect to the landing page, because `/profile` is still a stub (Step 4).
- `SECRET_KEY` comes from the `SECRET_KEY` environment variable, falling back to
  `secrets.token_hex(32)`. No secret is committed to the repository. With the
  fallback, restarting the server signs everyone out.

## Templates
- **Create:** none
- **Modify:**
  - `templates/base.html` — when signed in, the navbar shows the user's name and
    "Sign out"; otherwise it keeps "Sign in" and "Get started"
  - `templates/login.html` — repopulate `email` after an error

## Files to change
- `app.py`
- `database/db.py`
- `templates/base.html`
- `templates/login.html`
- `static/css/style.css` — style for the signed-in name in the navbar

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
- Internal links use `url_for()`
- Use Flask's built-in `session`; do not add Flask-Login or other packages
- Do not add a `next` redirect parameter
- Do not implement other stub routes (`/profile`, `/expenses/...`)

## Out of scope
- Protecting pages behind a login
- "Remember me", password reset and login rate limiting
- CSRF protection, including on `/logout`, which stays a `GET` route as listed in
  `CLAUDE.md`

## Definition of done
- [ ] Signing in with `demo@spendly.com` / `demo123` redirects to `/` and the
      navbar shows "Demo User" and "Sign out"
- [ ] A newly registered account can sign in
- [ ] The email works with different capitals and surrounding spaces
- [ ] A wrong password and an unknown email show the same error
- [ ] After an error, the email stays filled in and the password is empty
- [ ] While signed in, visiting `/login` or `/register` redirects to `/`
- [ ] Clicking "Sign out" returns to `/` and the navbar shows "Sign in" again
- [ ] Visiting `/logout` when not signed in redirects to `/` without an error
- [ ] App starts and runs on port 5001 with no errors
