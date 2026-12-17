# CyberNews

A cybersecurity news website built step by step during my Cyber Security Analyst training.
It collects cybersecurity news in one place and was built from scratch with
HTML, CSS, JavaScript, Python (Flask) and SQLite.

> All articles in this project are placeholders for training purposes.

## Features

- News dashboard with a featured story and article cards
- Category filter and live search (JavaScript)
- Individual article pages (`/article/<id>`)
- Articles stored in a SQLite database and served via a JSON API (`/api/articles`)
- User login with sessions and role-based access (`user` / `admin`)
- Admin area to create, edit and delete articles
- Login audit log with account lockout after repeated failed logins
- Custom error pages (400, 403, 404) and a responsive layout for mobile devices

## Security measures

| Threat | Protection |
|---|---|
| SQL injection | Parameterised queries (`?` placeholders), `int` route converters |
| Cross-site scripting (XSS) | Jinja auto-escaping, `textContent` instead of `innerHTML` |
| Cross-site request forgery (CSRF) | CSRF token in every form, `SameSite=Lax` cookies, logout/delete only via POST |
| Stolen password database | Passwords stored only as salted scrypt hashes (Werkzeug) |
| Brute-force attacks | Account lockout after 5 failed logins in 15 minutes, login audit log |
| User enumeration | Identical error message and timing for unknown users and wrong passwords |
| Unauthorised admin access | `admin_required` decorator checks the role in the database on every request |
| Session theft | `HttpOnly` session cookie, fresh session after login |
| Leaked secrets | Secret key generated locally in `instance/`, excluded from Git |

## Tech stack

HTML · CSS · JavaScript · Python 3 · Flask · Jinja2 · SQLite · Git/GitHub

## Project structure

```
CyberNews/
├── app.py              # Flask application (routes, login, admin, API)
├── init_db.py          # creates the articles table with seed data
├── create_user.py      # creates user accounts with hashed passwords
├── requirements.txt    # Python dependencies
├── templates/          # Jinja2 templates (base, index, article, login, admin ...)
└── static/
    ├── css/style.css
    ├── js/main.js      # loads articles, filter and search
    ├── js/admin.js     # confirmation dialog for deleting
    └── data/articles.json   # seed data
```

## Run it locally (Windows / PowerShell)

```powershell
git clone https://github.com/RaRun71/CyberNews.git
cd CyberNews
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python init_db.py
python create_user.py      # create an admin account
python app.py
```

Then open http://127.0.0.1:5000

## Before running in production

This is a training project. For a public deployment I would additionally:

- set `debug=False` and use a production WSGI server
- serve the site via HTTPS and set `SESSION_COOKIE_SECURE=True`
- add a per-IP rate limit and two-factor authentication for admins
- add a Content Security Policy and other security headers



This was the 1st plan for building the website:

1# CyberNews

A cybersecurity news website built step by step during my Cyber Security Analyst training.

## Planned features
- News dashboard with featured stories and article cards
- Categories, filters and search
- Individual article pages
- Flask backend with SQLite database
- User login, sessions and role-based admin area
- Secure handling of user input and credentials

## Tech stack
HTML, CSS, JavaScript, Python (Flask), SQLite