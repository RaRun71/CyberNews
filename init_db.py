import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "cybernews.db"
SEED_FILE = BASE_DIR / "static" / "data" / "articles.json"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

# Start fresh every time this script runs (development only!)
cursor.execute("DROP TABLE IF EXISTS articles")

cursor.execute("""
    CREATE TABLE articles (
        id              INTEGER PRIMARY KEY,
        title           TEXT NOT NULL,
        summary         TEXT NOT NULL,
        content         TEXT,
        category        TEXT NOT NULL,
        category_label  TEXT NOT NULL,
        source          TEXT NOT NULL,
        published_at    TEXT NOT NULL
    )
""")

# Seed data: reuse the articles from our JSON file
with open(SEED_FILE, encoding="utf-8") as file:
    articles = json.load(file)

for article in articles:
    cursor.execute("""
        INSERT INTO articles
            (title, summary, content, category, category_label, source, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        article["title"],
        article["summary"],
        article["summary"],
        article["category"],
        article["categoryLabel"],
        article["source"],
        article["date"],
    ))

connection.commit()

count = cursor.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
print(f"Database created: {DB_PATH} ({count} articles)")

connection.close()
