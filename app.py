import secrets
import sqlite3
from datetime import date
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "cybernews.db"
INSTANCE_DIR = BASE_DIR / "instance"
SECRET_KEY_FILE = INSTANCE_DIR / "secret_key"


def load_secret_key():
    """Read the secret key from a file that is NOT in Git (create it on first start)."""
    INSTANCE_DIR.mkdir(exist_ok=True)
    if not SECRET_KEY_FILE.exists():
        SECRET_KEY_FILE.write_text(secrets.token_hex(32))
    return SECRET_KEY_FILE.read_text().strip()


app = Flask(__name__)
app.config.update(
    SECRET_KEY=load_secret_key(),
    SESSION_COOKIE_HTTPONLY=True,     # JavaScript cannot read the session cookie
    SESSION_COOKIE_SAMESITE="Lax",    # cookie is not sent with most cross-site requests
)

# Used so that a login with an unknown username takes as long as a wrong password
DUMMY_HASH = generate_password_hash("dummy-password-for-timing")


def get_db():
    """Open a connection to the SQLite database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row   # access columns by name
    return connection


# ===== CSRF protection for all forms =====
def get_csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = get_csrf_token


@app.before_request
def check_csrf():
    if request.method == "POST":
        sent_token = request.form.get("csrf_token", "")
        expected_token = session.get("csrf_token", "")
        if not expected_token or not secrets.compare_digest(sent_token, expected_token):
            abort(400)

# ===== Login audit log and brute-force protection =====
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 15


def init_audit_table():
    """Create the table for the login audit log (only if it does not exist yet)."""
    connection = get_db()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS login_attempts (
            id            INTEGER PRIMARY KEY,
            attempted_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            username      TEXT NOT NULL,
            ip_address    TEXT NOT NULL,
            user_agent    TEXT,
            result        TEXT NOT NULL CHECK (result IN ('success', 'failure', 'blocked'))
        )
    """)
    connection.commit()
    connection.close()


init_audit_table()


def log_login_attempt(username, result):
    """Write one login attempt into the audit log."""
    connection = get_db()
    connection.execute("""
        INSERT INTO login_attempts (username, ip_address, user_agent, result)
        VALUES (?, ?, ?, ?)
    """, (
        username[:100],
        request.remote_addr or "unknown",
        request.headers.get("User-Agent", "")[:200],
        result,
    ))
    connection.commit()
    connection.close()


def is_locked_out(username):
    """True if this username had too many failed logins in the last minutes."""
    connection = get_db()
    failures = connection.execute("""
        SELECT COUNT(*) FROM login_attempts
        WHERE username = ?
          AND result = 'failure'
          AND attempted_at >= datetime('now', ?)
    """, (username, f"-{LOCKOUT_MINUTES} minutes")).fetchone()[0]
    connection.close()
    return failures >= MAX_FAILED_ATTEMPTS


# ===== Access control =====
def admin_required(view):
    """Only let logged-in users with the role 'admin' through."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))

        # Check the role in the database on every request – not only in the session
        connection = get_db()
        user = connection.execute(
            "SELECT role FROM users WHERE id = ?", (session["user_id"],)
        ).fetchone()
        connection.close()

        if user is None or user["role"] != "admin":
            abort(403)

        return view(*args, **kwargs)
    return wrapped_view

# ===== Public pages =====
@app.route("/")
def index():
    connection = get_db()
    featured = connection.execute("""
        SELECT * FROM articles
        ORDER BY published_at DESC
        LIMIT 1
    """).fetchone()
    connection.close()
    return render_template("index.html", featured=featured)


@app.route("/article/<int:article_id>")
def article(article_id):
    connection = get_db()
    row = connection.execute(
        "SELECT * FROM articles WHERE id = ?", (article_id,)
    ).fetchone()
    connection.close()

    if row is None:
        abort(404)

    return render_template("article.html", article=row)


@app.route("/api/articles")
def api_articles():
    connection = get_db()
    rows = connection.execute("""
        SELECT id, title, summary, category, category_label, source, published_at
        FROM articles
        ORDER BY published_at DESC
    """).fetchall()
    connection.close()

    articles = []
    for row in rows:
        articles.append({
            "id": row["id"],
            "title": row["title"],
            "summary": row["summary"],
            "category": row["category"],
            "categoryLabel": row["category_label"],
            "source": row["source"],
            "date": row["published_at"],
        })

    return jsonify(articles)


# ===== Login and logout =====
@app.route("/login", methods=["GET", "POST"])
def login():
    error = None

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        # 1. Too many failed attempts? Then do not even check the password.
        if is_locked_out(username):
            log_login_attempt(username, "blocked")
            error = f"Too many failed attempts. Please wait {LOCKOUT_MINUTES} minutes and try again."
            return render_template("login.html", error=error), 429

        connection = get_db()
        user = connection.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        connection.close()

        # 2. Always check a hash, even if the user does not exist
        password_hash = user["password_hash"] if user else DUMMY_HASH
        password_ok = check_password_hash(password_hash, password)

        if user and password_ok:
            log_login_attempt(username, "success")
            session.clear()                      # start a fresh session
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("index"))

        log_login_attempt(username, "failure")
        error = "Invalid username or password."

    return render_template("login.html", error=error)

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("index"))

# ===== Admin area =====
@app.route("/admin")
@admin_required
def admin_dashboard():
    connection = get_db()
    articles = connection.execute("""
        SELECT id, title, category_label, published_at
        FROM articles
        ORDER BY published_at DESC
    """).fetchall()
    connection.close()
    return render_template("admin.html", articles=articles)

# ===== Article form: allowed categories and input validation =====
CATEGORIES = {
    "malware": "Malware",
    "phishing": "Phishing",
    "vulnerabilities": "Vulnerabilities",
    "data-breaches": "Data Breaches",
    "ransomware": "Ransomware",
}


def validate_article_form(form):
    """Read the form fields and check them. Returns (data, errors)."""
    data = {
        "title": form.get("title", "").strip(),
        "summary": form.get("summary", "").strip(),
        "content": form.get("content", "").strip(),
        "category": form.get("category", ""),
        "source": form.get("source", "").strip(),
        "published_at": form.get("published_at", ""),
    }
    errors = []

    if not 5 <= len(data["title"]) <= 200:
        errors.append("Title must be between 5 and 200 characters.")
    if not 10 <= len(data["summary"]) <= 500:
        errors.append("Summary must be between 10 and 500 characters.")
    if len(data["content"]) > 10000:
        errors.append("Content must not be longer than 10,000 characters.")
    if data["category"] not in CATEGORIES:
        errors.append("Please choose a valid category.")
    if not 2 <= len(data["source"]) <= 100:
        errors.append("Source must be between 2 and 100 characters.")
    try:
        date.fromisoformat(data["published_at"])
    except ValueError:
        errors.append("Please enter a valid date.")

    return data, errors


@app.route("/admin/articles/new", methods=["GET", "POST"])
@admin_required
def admin_new_article():
    data = {"published_at": date.today().isoformat()}
    errors = []

    if request.method == "POST":
        data, errors = validate_article_form(request.form)

        if not errors:
            connection = get_db()
            connection.execute("""
                INSERT INTO articles
                    (title, summary, content, category, category_label, source, published_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                data["title"],
                data["summary"],
                data["content"],
                data["category"],
                CATEGORIES[data["category"]],
                data["source"],
                data["published_at"],
            ))
            connection.commit()
            connection.close()

            flash("Article created.")
            return redirect(url_for("admin_dashboard"))

    return render_template("article_form.html", data=data, errors=errors,
                           categories=CATEGORIES, form_title="New article")


@app.route("/admin/articles/<int:article_id>/edit", methods=["GET", "POST"])
@admin_required
def admin_edit_article(article_id):
    connection = get_db()
    row = connection.execute(
        "SELECT * FROM articles WHERE id = ?", (article_id,)
    ).fetchone()

    if row is None:
        connection.close()
        abort(404)

    if request.method == "POST":
        data, errors = validate_article_form(request.form)

        if not errors:
            connection.execute("""
                UPDATE articles
                SET title = ?, summary = ?, content = ?, category = ?,
                    category_label = ?, source = ?, published_at = ?
                WHERE id = ?
            """, (
                data["title"],
                data["summary"],
                data["content"],
                data["category"],
                CATEGORIES[data["category"]],
                data["source"],
                data["published_at"],
                article_id,
            ))
            connection.commit()
            connection.close()

            flash("Article updated.")
            return redirect(url_for("admin_dashboard"))
    else:
        data = dict(row)
        errors = []

    connection.close()
    return render_template("article_form.html", data=data, errors=errors,
                           categories=CATEGORIES, form_title="Edit article")


@app.route("/admin/articles/<int:article_id>/delete", methods=["POST"])
@admin_required
def admin_delete_article(article_id):
    connection = get_db()
    cursor = connection.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    connection.commit()
    connection.close()

    if cursor.rowcount == 0:
        abort(404)

    flash("Article deleted.")
    return redirect(url_for("admin_dashboard"))

# ===== Admin: login audit log =====
@app.route("/admin/logins")
@admin_required
def admin_logins():
    connection = get_db()
    attempts = connection.execute("""
        SELECT attempted_at, username, ip_address, user_agent, result
        FROM login_attempts
        ORDER BY id DESC
        LIMIT 100
    """).fetchall()
    summary = connection.execute("""
        SELECT result, COUNT(*) AS total
        FROM login_attempts
        WHERE attempted_at >= datetime('now', '-1 day')
        GROUP BY result
    """).fetchall()
    top_failures = connection.execute("""
        SELECT username, COUNT(*) AS total
        FROM login_attempts
        WHERE result != 'success'
          AND attempted_at >= datetime('now', '-1 day')
        GROUP BY username
        ORDER BY total DESC
        LIMIT 5
    """).fetchall()
    connection.close()

    return render_template("admin_logins.html", attempts=attempts,
                           summary=summary, top_failures=top_failures)

# ===== Custom error pages =====
@app.errorhandler(400)
def bad_request(error):
    return render_template(
        "error.html", code=400, title="Bad request",
        message="The request could not be processed. Please reload the page and try again.",
    ), 400


@app.errorhandler(403)
def forbidden(error):
    return render_template(
        "error.html", code=403, title="Access denied",
        message="You do not have permission to view this page.",
    ), 403


@app.errorhandler(404)
def not_found(error):
    return render_template(
        "error.html", code=404, title="Page not found",
        message="The page you are looking for does not exist.",
    ), 404

if __name__ == "__main__":
    app.run(debug=True)