import sqlite3
from pathlib import Path

from flask import Flask, abort, jsonify, render_template

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "cybernews.db"

app = Flask(__name__)


def get_db():
    """Open a connection to the SQLite database."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row   # access columns by name
    return connection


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


if __name__ == "__main__":
    app.run(debug=True)