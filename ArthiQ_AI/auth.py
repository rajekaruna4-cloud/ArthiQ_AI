
import hashlib
import hmac
import os
import sqlite3
import db


# ==========================================
# PASSWORD HASHING
# ==========================================

def _h(password, salt):

    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1
    )


# ==========================================
# USER REGISTRATION
# ==========================================

def register(name, password, profile):

    name = name.strip()

    allowed_profiles = [
        "Student",
        "Working / Business Professional",
        "Home Maker"
    ]

    if len(name) < 3:
        return "Username must contain at least 3 characters."

    if len(password) < 8:
        return "Password must contain at least 8 characters."

    if profile not in allowed_profiles:
        return "Please select a valid profile."

    salt = os.urandom(16)

    hashed_password = _h(password, salt)

    try:

        db.run(
            """
            INSERT INTO users (
                name,
                pw,
                salt,
                profile
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                hashed_password,
                salt,
                profile
            )
        )

    except sqlite3.IntegrityError:

        return "This username already exists. Please choose another."

    return None


# ==========================================
# USER LOGIN
# ==========================================

def login(name, password):

    name = name.strip()

    if not name or not password:
        return None

    r = db.run(
        """
        SELECT id, pw, salt
        FROM users
        WHERE name=?
        """,
        (name,)
    )

    if not r:
        return None

    user_id = r[0][0]
    stored_password = r[0][1]
    salt = r[0][2]

    entered_password = _h(password, salt)

    if hmac.compare_digest(
        stored_password,
        entered_password
    ):
        return user_id

    return None
