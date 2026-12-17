import os
import sqlite3
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR", "."))
DB_PATH = DATA_DIR / "app.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id  INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS bots (
    bot_id TEXT PRIMARY KEY,
    account_id INTEGER UNIQUE REFERENCES accounts(id),
    name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    greeting TEXT NOT NULL DEFAULT '',
    instructions TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT '#2563eb',
    suggestions TEXT NOT NULL DEFAULT '[]'
);



CREATE TABLE IF NOT EXISTS sessions (
   token TEXT PRIMARY KEY,
   account_id INTEGER NOT NULL REFERENCES accounts(id),
   created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
   
   
   );
   
   
CREATE TABLE IF NOT EXISTS conversations(
 id TEXT PRIMARY KEY,
 bot_id TEXT NOT NULL REFERENCES bots(bot_id) ON DELETE CASCADE,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP


);

CREATE TABLE IF NOT EXISTS messages(
 id INTEGER PRIMARY KEY,
 conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE ,
 role TEXT NOT NULL,
 content TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 unanswered INTEGER NOT NULL DEFAULT 0


);


CREATE TABLE IF NOT EXISTS feedback(
message_id INTEGER PRIMARY KEY REFERENCES messages(id) ON DELETE CASCADE,
rating INTEGER NOT NULL CHECK (rating IN (1,-1)),
comment TEXT NOT NULL DEFAULT '',
created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP


);


"""

def init_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = connect()
    conn.executescript(SCHEMA)
    conn.close()


if __name__ == '__main__':
    init_db()
    print("Database ready:", DB_PATH.resolve())