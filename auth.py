import hashlib
import re
import secrets
import sqlite3
from db import connect
import hmac

# name@domain.tld: no spaces, one @, a dot in the domain, and a 2+ letter ending (.com, .am, .co.uk)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + "$" + digest.hex()

def verify_password(password, stored):
    salt_hex, digest_hex = stored.split("$")
    salt = bytes.fromhex(salt_hex)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return hmac.compare_digest(digest.hex(), digest_hex)



class EmailTaken(Exception):
    pass

def create_account(email, password):
    email = email.strip().lower()
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        raise ValueError("Please enter a valid email address, like name@company.com")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long")
    conn = connect()
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO accounts (email, password_hash) VALUES (?, ?)",
                (email, hash_password(password)),
            )
    except sqlite3.IntegrityError:
        raise EmailTaken()
    finally:
        conn.close()
    return cur.lastrowid



class BadLogin(Exception):
    pass

def login(email, password):
    email = email.strip().lower()
    conn = connect()
    try:
        row = conn.execute(
            "SELECT id, password_hash FROM accounts WHERE email = ?",
            (email,),
        ).fetchone()
        if row is None or not verify_password(password, row["password_hash"]):
            raise BadLogin()
        token = secrets.token_urlsafe(32)
        with conn:
            conn.execute(
                "INSERT INTO sessions (token, account_id) VALUES (?,?)",
                (token, row["id"]),
            )
    finally:
        conn.close()
    return token


def account_for_token(token):
    conn = connect()
    try:
        row = conn.execute(
            "SELECT accounts.id, accounts.email FROM sessions "
            "JOIN accounts ON accounts.id = sessions.account_id "
            "WHERE sessions.token = ?",
            (token,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else None


def logout(token):
    conn = connect()
    try:
        with conn:
            conn.execute("DELETE from sessions WHERE token = ? ", (token,))
    finally:
         conn.close()

