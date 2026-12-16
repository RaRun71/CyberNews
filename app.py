import sqlite3
from pathlib import Path

from flask import Flask, jsonify, render_template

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
    return render_template("index.html")


@app.route("/article")
def article():
    return render_template("article.html")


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