# """Database helpers for insta-unfollower.

# This version stores instagram numeric id (insta_user_id) to avoid repeated username->id lookups.
# """

# import sqlite3
# from datetime import datetime
# from typing import Optional

# def get_connection(db_path: str) -> sqlite3.Connection:
#     conn = sqlite3.connect(db_path)
#     conn.row_factory = sqlite3.Row
#     return conn


# def init_db(db_path: str) -> None:
#     """Create the users table if it doesn't exist (idempotent)."""
#     conn = get_connection(db_path)
#     cur = conn.cursor()
#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS users (
#         id INTEGER PRIMARY KEY AUTOINCREMENT,
#         username TEXT UNIQUE,
#         insta_user_id INTEGER,
#         followed_back INTEGER DEFAULT 0,
#         created_at TEXT DEFAULT CURRENT_TIMESTAMP,
#         updated_at TEXT
#     )
#     """)
#     conn.commit()
#     conn.close()


# def add_user(db_path: str, username: str, followed_back: int = 0, insta_user_id: Optional[int] = None) -> None:
#     """Insert a user if not exists. Keeps backward compatibility."""
#     conn = get_connection(db_path)
#     cur = conn.cursor()
#     try:
#         now = datetime.utcnow().isoformat()
#         cur.execute("""
#             INSERT OR IGNORE INTO users (username, insta_user_id, followed_back, created_at, updated_at)
#             VALUES (?, ?, ?, ?, ?)
#         """, (username, insta_user_id, int(bool(followed_back)), now, now))
#         conn.commit()
#     finally:
#         conn.close()


# def list_users(db_path: str) -> list[sqlite3.Row]:
#     """Return all users ordered by id (rows contain username, followed_back, insta_user_id)."""
#     conn = get_connection(db_path)
#     try:
#         cur = conn.cursor()
#         cur.execute("SELECT username, insta_user_id, followed_back FROM users ORDER BY id")
#         return cur.fetchall()
#     finally:
#         conn.close()


# def get_user(db_path: str, username: str) -> Optional[sqlite3.Row]:
#     """Fetch single user row by username (or None)."""
#     conn = get_connection(db_path)
#     try:
#         cur = conn.cursor()
#         cur.execute("SELECT id, username, insta_user_id, followed_back, created_at, updated_at FROM users WHERE username = ?", (username,))
#         row = cur.fetchone()
#         return row
#     finally:
#         conn.close()


# def remove_user(db_path: str, username: str) -> bool:
#     """Remove a user by username. Returns True if removed."""
#     conn = get_connection(db_path)
#     try:
#         cur = conn.cursor()
#         cur.execute("DELETE FROM users WHERE username = ?", (username,))
#         conn.commit()
#         return cur.rowcount > 0
#     finally:
#         conn.close()


# def remove_non_followers(db_path: str) -> int:
#     """Remove users where `followed_back` is false (0). Returns number removed."""
#     conn = get_connection(db_path)
#     try:
#         cur = conn.cursor()
#         cur.execute("DELETE FROM users WHERE followed_back = 0")
#         removed = cur.rowcount
#         conn.commit()
#         return removed
#     finally:
#         conn.close()
# def mark_unfollowed(db_path: str, username: str) -> None:
#     """Mark a user as processed/unfollowed so we don't reprocess them."""
#     conn = get_connection(db_path)
#     try:
#         cur = conn.cursor()
#         cur.execute("UPDATE users SET followed_back = 1, updated_at = CURRENT_TIMESTAMP WHERE username = ?", (username,))
#         conn.commit()
#     finally:
#         conn.close()


# def upsert_user(db_path: str, username: str, followed_back: int = 0, insta_user_id: Optional[int] = None) -> None:
#     """
#     Insert or update a user. If insta_user_id is provided, it will be stored/updated.
#     Uses SQLite UPSERT feature (ON CONFLICT DO UPDATE).
#     """
#     conn = get_connection(db_path)
#     try:
#         cur = conn.cursor()
#         now = datetime.utcnow().isoformat()
#         # Try to update first (to set updated_at)
#         if insta_user_id is not None:
#             cur.execute("""
#                 INSERT INTO users (username, insta_user_id, followed_back, created_at, updated_at)
#                 VALUES (?, ?, ?, ?, ?)
#                 ON CONFLICT(username) DO UPDATE SET
#                   insta_user_id=excluded.insta_user_id,
#                   followed_back=excluded.followed_back,
#                   updated_at=excluded.updated_at
#             """, (username, insta_user_id, int(bool(followed_back)), now, now))
#         else:
#             cur.execute("""
#                 INSERT INTO users (username, insta_user_id, followed_back, created_at, updated_at)
#                 VALUES (?, NULL, ?, ?, ?)
#                 ON CONFLICT(username) DO UPDATE SET
#                   followed_back=excluded.followed_back,
#                   updated_at=excluded.updated_at
#             """, (username, int(bool(followed_back)), now, now))
#         conn.commit()
#     finally:
#         conn.close()


"""Database helpers for insta-unfollower.

This version stores instagram numeric id (insta_user_id) to avoid repeated username->id lookups.
"""

import sqlite3
from datetime import datetime
from typing import Optional

def get_connection(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str) -> None:
    """Create the users table if it doesn't exist (idempotent)."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        insta_user_id INTEGER,
        followed_back INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT
    )
    """)
    conn.commit()
    conn.close()


def add_user(db_path: str, username: str, followed_back: int = 0, insta_user_id: Optional[int] = None) -> None:
    """Insert a user if not exists. Keeps backward compatibility."""
    conn = get_connection(db_path)
    cur = conn.cursor()
    try:
        now = datetime.utcnow().isoformat()
        cur.execute("""
            INSERT OR IGNORE INTO users (username, insta_user_id, followed_back, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?)
        """, (username, insta_user_id, int(bool(followed_back)), now, now))
        conn.commit()
    finally:
        conn.close()


def list_users(db_path: str) -> list[sqlite3.Row]:
    """Return all users ordered by id (rows contain username, followed_back, insta_user_id)."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT username, insta_user_id, followed_back FROM users ORDER BY id")
        return cur.fetchall()
    finally:
        conn.close()


def get_user(db_path: str, username: str) -> Optional[sqlite3.Row]:
    """Fetch single user row by username (or None)."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, username, insta_user_id, followed_back, created_at, updated_at FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return row
    finally:
        conn.close()


def remove_user(db_path: str, username: str) -> bool:
    """Remove a user by username. Returns True if removed."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE username = ?", (username,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def remove_non_followers(db_path: str) -> int:
    """Remove users where `followed_back` is false (0). Returns number removed."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM users WHERE followed_back = 0")
        removed = cur.rowcount
        conn.commit()
        return removed
    finally:
        conn.close()


def mark_unfollowed(db_path: str, username: str) -> None:
    """Mark a user as processed/unfollowed so we don't reprocess them."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET followed_back = 1, updated_at = CURRENT_TIMESTAMP WHERE username = ?", (username,))
        conn.commit()
    finally:
        conn.close()


def upsert_user(db_path: str, username: str, followed_back: int = 0, insta_user_id: Optional[int] = None) -> None:
    """
    Insert or update a user. If insta_user_id is provided, it will be stored/updated.
    Uses SQLite UPSERT feature (ON CONFLICT DO UPDATE).
    """
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        now = datetime.utcnow().isoformat()
        if insta_user_id is not None:
            cur.execute("""
                INSERT INTO users (username, insta_user_id, followed_back, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                  insta_user_id=excluded.insta_user_id,
                  followed_back=excluded.followed_back,
                  updated_at=excluded.updated_at
            """, (username, insta_user_id, int(bool(followed_back)), now, now))
        else:
            cur.execute("""
                INSERT INTO users (username, insta_user_id, followed_back, created_at, updated_at)
                VALUES (?, NULL, ?, ?, ?)
                ON CONFLICT(username) DO UPDATE SET
                  followed_back=excluded.followed_back,
                  updated_at=excluded.updated_at
            """, (username, int(bool(followed_back)), now, now))
        conn.commit()
    finally:
        conn.close()
