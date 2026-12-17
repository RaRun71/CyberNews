import secrets
import sqlite3
from functools import wraps
from pathlib import Path

from flask import (Flask, abort, jsonify, redirect, render_template,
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

        connection = get_db()
        user = connection.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        connection.close()

        # Always check a hash, even if the user does not exist
        password_hash = user["password_hash"] if user else DUMMY_HASH
        password_ok = check_password_hash(password_hash, password)

        if user and password_ok:
            session.clear()                      # start a fresh session
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("index"))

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

if __name__ == "__main__":
    app.run(debug=True)