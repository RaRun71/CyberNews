import sqlite3
from getpass import getpass
from pathlib import Path

from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "cybernews.db"

connection = sqlite3.connect(DB_PATH)

connection.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id             INTEGER PRIMARY KEY,
        username       TEXT NOT NULL UNIQUE,
        password_hash  TEXT NOT NULL,
        role           TEXT NOT NULL CHECK (role IN ('user', 'admin'))
    )
""")

username = input("Username: ").strip()
password = getpass("Password (input is hidden): ")
password_repeat = getpass("Repeat password: ")
role = input("Role (user/admin): ").strip().lower()

if not username:
    print("Error: username must not be empty.")
elif password != password_repeat:
    print("Error: passwords do not match.")
elif len(password) < 12:
    print("Error: password must be at least 12 characters long.")
elif role not in ("user", "admin"):
    print("Error: role must be 'user' or 'admin'.")
else:
    password_hash = generate_password_hash(password)
    try:
        connection.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, password_hash, role),
        )
        connection.commit()
        print(f"User '{username}' with role '{role}' created.")
    except sqlite3.IntegrityError:
        print(f"Error: user '{username}' already exists.")

connection.close()