import json
import shutil
import sqlite3
from pathlib import Path
import re
from db import connect, DATA_DIR



WORKSPACES = DATA_DIR / "workspaces"

def bot_dir(bot_id):
    return WORKSPACES / bot_id


def load_config(bot_id):
    conn = connect()
    row = conn.execute(
        "SELECT name, account_id, greeting, instructions, color, suggestions FROM bots WHERE bot_id = ?",
        (bot_id,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    config = dict(row)
    # stored as JSON text, e.g. '["Opening hours?"]'; the rest of the code gets a real list
    config["suggestions"] = json.loads(config["suggestions"])
    return config

def update_settings(bot_id, greeting, instructions, color, suggestions):
    conn = connect()
    try:
        with conn:
            conn.execute(
                "UPDATE bots SET greeting = ?, instructions = ?, color = ?, suggestions = ? WHERE bot_id = ?",
                (greeting, instructions, color, json.dumps(suggestions), bot_id),
            )
    finally:
        conn.close()



def find_bot_for_account(account_id):
    conn = connect()
    row = conn.execute(
        "SELECT bot_id, name, greeting, instructions, color, suggestions FROM bots WHERE account_id = ?",
        (account_id,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    bot = dict(row)
    bot["suggestions"] = json.loads(bot["suggestions"])
    return bot


def list_files(bot_id):
    folder = bot_dir(bot_id)/ "files"
    return sorted(p.name for p in folder.glob("*.txt"))



def delete_file(bot_id, name):
    path = bot_dir(bot_id) / "files" / Path(name).name
    if not path.is_file():
        raise FileNotFoundError(name)
    path.unlink()
    if not list_files(bot_id):
        shutil.rmtree(bot_dir(bot_id)  / "index", ignore_errors=True)



def make_bot_id(name):
    text = name.lower().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


class AlreadyHasBot(Exception):
    pass

def create_bot(name, account_id):
    bot_id = make_bot_id(name)
    if not bot_id:
        raise ValueError("Name must contain letters or numbers")
    conn = connect()
    try:
        existing = conn.execute(
            "SELECT bot_id FROM bots WHERE account_id = ? ", (account_id,)
        ).fetchone()
        if existing:
            raise AlreadyHasBot(existing["bot_id"])
        with conn:
            conn.execute(
                "INSERT INTO bots (bot_id, account_id,name) VALUES (?,?, ?)",
                (bot_id, account_id, name.strip()),
            )
    except sqlite3.IntegrityError:
        raise FileExistsError(bot_id)
    finally:
        conn.close()
    (bot_dir(bot_id) / "files").mkdir(parents=True, exist_ok=True)
    return bot_id



def delete_bot(bot_id):
    if make_bot_id(bot_id) != bot_id:
        raise ValueError("invalid bot id")
    conn = connect()
    try:
        with conn:
            deleted = conn.execute("DELETE FROM bots WHERE bot_id = ?", (bot_id,)).rowcount
    finally:
        conn.close()
    if deleted == 0:
        raise FileNotFoundError(bot_id)
    shutil.rmtree(bot_dir(bot_id), ignore_errors=True)






def list_bots():
    conn = connect()
    rows = conn.execute("SELECT bot_id FROM bots ORDER BY bot_id").fetchall()
    conn.close()
    return [r["bot_id"] for r in rows]


if __name__ == "__main__":
    for name in ["Joe's Pizza", "Brightway Bakery", "  Smith & Sons Ltd.  ", "Café Río", "!!!"]:
        print(repr(name), "->", repr(make_bot_id(name)))