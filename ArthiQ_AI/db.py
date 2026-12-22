
import sqlite3
import os
from pathlib import Path


# ==========================================
# DATABASE PATH
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

PATH = os.getenv(
    "ARTHIQ_DB",
    str(BASE_DIR / "arthiq.db")
)


# ==========================================
# DATABASE TABLES
# ==========================================

SCHEMA = """

CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE,
    pw BLOB,
    salt BLOB,
    salary REAL DEFAULT 0,
    opening REAL DEFAULT 0,
    lang TEXT DEFAULT 'English',
    profile TEXT DEFAULT 'Not Selected'
);


CREATE TABLE IF NOT EXISTS tx(
    id INTEGER PRIMARY KEY,
    uid INT,
    date TEXT,
    description TEXT,
    amount REAL,
    type TEXT,
    category TEXT,
    method TEXT,
    ikey TEXT,
    UNIQUE(uid, ikey)
);


CREATE TABLE IF NOT EXISTS bills(
    id INTEGER PRIMARY KEY,
    uid INT,
    name TEXT,
    amount REAL,
    due TEXT,
    paid INT DEFAULT 0
);


CREATE TABLE IF NOT EXISTS goals(
    id INTEGER PRIMARY KEY,
    uid INT,
    name TEXT,
    target REAL,
    saved REAL DEFAULT 0,
    deadline TEXT
);


CREATE TABLE IF NOT EXISTS budgets(
    uid INT,
    category TEXT,
    amount REAL,
    PRIMARY KEY(uid, category)
);


CREATE TABLE IF NOT EXISTS chats(
    id INTEGER PRIMARY KEY,
    uid INT,
    title TEXT
);


CREATE TABLE IF NOT EXISTS msgs(
    id INTEGER PRIMARY KEY,
    chat INT,
    role TEXT,
    text TEXT,
    at TEXT DEFAULT (datetime('now','localtime'))
);

"""


# ==========================================
# DATABASE CONNECTION
# ==========================================

def connect():

    c = sqlite3.connect(
        PATH,
        timeout=30
    )

    c.row_factory = None

    return c


# ==========================================
# EXECUTE SQL QUERIES
# ==========================================

def run(sql, args=()):

    c = connect()

    try:

        with c:

            cur = c.execute(sql, args)

            if cur.description:

                return cur.fetchall()

            return cur.lastrowid if cur.rowcount else 0

    finally:

        c.close()


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def init():

    c = connect()

    try:

        # Create tables if they do not exist
        c.executescript(SCHEMA)

        # Get existing users table columns
        columns = [
            row[1]
            for row in c.execute(
                "PRAGMA table_info(users)"
            ).fetchall()
        ]

        # Add profile column for older databases
        if "profile" not in columns:

            c.execute("""
                ALTER TABLE users
                ADD COLUMN profile TEXT DEFAULT 'Not Selected'
            """)

        # Ensure old NULL profiles have a fallback value
        c.execute("""
            UPDATE users
            SET profile = 'Not Selected'
            WHERE profile IS NULL OR TRIM(profile) = ''
        """)

        c.commit()

    finally:

        c.close()
