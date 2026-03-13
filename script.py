# create_user.py
import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash
from models import DB_PATH  # uses the same DB_PATH as your app


def create_user():
    username = input("Enter new username: ").strip()
    if not username:
        print("Username cannot be empty.")
        return

    password = getpass("Enter password: ")
    confirm = getpass("Confirm password: ")

    if password != confirm:
        print("Passwords do not match.")
        return

    if not password:
        print("Password cannot be empty.")
        return

    password_hash = generate_password_hash(password)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    try:
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        conn.commit()
        print(f"User '{username}' created successfully.")
    except sqlite3.IntegrityError:
        print(f"Username '{username}' already exists.")
    finally:
        conn.close()


if __name__ == "__main__":
    create_user()
