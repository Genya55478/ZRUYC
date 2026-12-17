"""End-to-end test of the chatbot platform's API.

Needs the backend and Ollama running:
    .venv/bin/uvicorn server:app --port 8000 --reload
    .venv/bin/python e2e_test.py

It signs up two throwaway accounts (qa-xxxx@example.test), builds one bot,
chats with it like a website visitor, checks the dashboard data, then
deletes the bot again. The two test accounts stay in app.db.
"""
import json
import os
import secrets
import sqlite3
import sys
from pathlib import Path

import httpx

BASE = os.environ.get("BASE_URL", "http://localhost:8000")
ROOT = Path(__file__).parent
TIMEOUT = httpx.Timeout(10, read=180)  # the LLM can take a while to answer

results = []


def check(name, ok, detail=""):
    """ok: True = pass, False = fail, None = warning (works, but worth a look)."""
    results.append(ok)
    mark = {True: "PASS", False: "FAIL", None: "WARN"}[ok]
    print(f"[{mark}] {name}" + (f"  ->  {detail}" if detail else ""), flush=True)
    return ok


def new_account():
    """Sign up and log in a fresh account; returns a client holding its session cookie."""
    client = httpx.Client(base_url=BASE, timeout=TIMEOUT)
    email = f"qa-{secrets.token_hex(4)}@example.test"
    password = secrets.token_urlsafe(12)
    r = client.post("/api/signup", json={"email": email, "password": password})
    assert r.status_code == 201, f"signup failed: {r.status_code} {r.text}"
    r = client.post("/api/login", json={"email": email, "password": password})
    assert r.status_code == 204, f"login failed: {r.status_code} {r.text}"
    return client, email, password


def section(title):
    print(f"\n== {title} ==", flush=True)


HOURS = (
    "QA Bakery is open Monday to Friday from 8am to 6pm and on Saturday from 9am to 2pm. "
    "We are closed on Sundays. Our shop is at 12 Flour Street."
)
PRICES = (
    "A loaf of sourdough bread costs 4 euros. A croissant costs 2 euros. "
    "We deliver cakes inside the city for a delivery fee of 5 euros."
)


def main():
    anon = httpx.Client(base_url=BASE, timeout=TIMEOUT)

    section("Accounts and login")
    check("Dashboard data needs login (/api/me without cookie -> 401)",
          anon.get("/api/me").status_code == 401)
    check("Creating a bot needs login (-> 401)",
          anon.post("/api/bots", json={"name": "x"}).status_code == 401)
    check("Signup rejects short password (-> 400)",
          anon.post("/api/signup", json={"email": "a@b.test", "password": "short"}).status_code == 400)
    check("Signup rejects email without @ (-> 400)",
          anon.post("/api/signup", json={"email": "nope", "password": "longenough1"}).status_code == 400)

    owner, email, password = new_account()
    check("Signup + login of a new company works", True, email)
    check("Same email can't sign up twice (-> 409)",
          anon.post("/api/signup", json={"email": email.upper(), "password": password}).status_code == 409)
    check("Wrong password is refused (-> 401)",
          anon.post("/api/login", json={"email": email, "password": password + "x"}).status_code == 401)
    me = owner.get("/api/me")
    check("/api/me returns the logged-in email", me.status_code == 200 and me.json()["email"] == email)
    check("New account has no bot yet", owner.get("/api/my-bot").json() is None)

    section("Create the chatbot")
    name = f"QA Bakery {secrets.token_hex(3)}"
    r = owner.post("/api/bots", json={"name": name})
    if not check("Create bot (-> 201)", r.status_code == 201, r.text):
        return
    bot_id = r.json()["bot_id"]
    print(f"   bot_id = {bot_id}")
    check("A company can only have one bot (-> 409)",
          owner.post("/api/bots", json={"name": name + " two"}).status_code == 409)
    r = anon.get(f"/api/bots/{bot_id}")
    check("Public bot info works without login (used by the widget)",
          r.status_code == 200 and r.json()["name"] == name)
    check("Unknown bot id -> 404", anon.get("/api/bots/does-not-exist-123").status_code == 404)
    r = anon.post(f"/api/bots/{bot_id}/chat", json={"question": "hi"})
    check("Chat before any documents is refused (-> 409)", r.status_code == 409, r.text)

    section("Upload documents and build")
    r = owner.post(f"/api/bots/{bot_id}/files", files=[("files", ("menu.pdf", b"%PDF", "application/pdf"))])
    check("Non-.txt upload is rejected (-> 400)", r.status_code == 400, r.text)
    r = owner.post(f"/api/bots/{bot_id}/files", files=[
        ("files", ("hours.txt", HOURS.encode(), "text/plain")),
        ("files", ("prices.txt", PRICES.encode(), "text/plain")),
    ])
    check("Upload two .txt files", r.status_code == 200 and r.json()["saved"] == ["hours.txt", "prices.txt"], r.text)
    check("Documents list shows both files",
          owner.get(f"/api/bots/{bot_id}/files").json() == ["hours.txt", "prices.txt"])
    r = owner.post(f"/api/bots/{bot_id}/index")
    check("Build chatbot (index)", r.status_code == 200 and r.json()["chunks"] > 0, r.text)

    section("Visitor chats through the widget (no login)")
    q1 = "What time do you open on Saturday?"
    r = anon.post(f"/api/bots/{bot_id}/chat", json={"question": q1})
    ok = r.status_code == 200
    data = r.json() if ok else {}
    reply1 = data.get("reply", r.text)
    conv1 = data.get("conversation_id")
    check("Visitor gets an answer", ok, reply1[:120])
    check("Answer is correct (mentions 9)", ok and "9" in reply1, reply1[:120])
    check("Answer cites hours.txt as source", ok and "hours.txt" in data.get("sources", []), str(data.get("sources")))

    q2 = "And when do you close that day?"
    history = [{"role": "user", "content": q1}, {"role": "assistant", "content": reply1}]
    r = anon.post(f"/api/bots/{bot_id}/chat", json={"question": q2, "history": history, "conversation_id": conv1})
    reply2 = r.json().get("reply", "") if r.status_code == 200 else r.text
    check("Follow-up stays in the same conversation",
          r.status_code == 200 and r.json()["conversation_id"] == conv1, reply2[:120])
    check("Follow-up uses history (mentions 2)", "2" in reply2, reply2[:120])

    q3 = "Can I pay with Bitcoin?"
    r = anon.post(f"/api/bots/{bot_id}/chat", json={"question": q3, "conversation_id": "made-up-id"})
    reply3 = r.json().get("reply", "") if r.status_code == 200 else r.text
    conv3 = r.json().get("conversation_id") if r.status_code == 200 else None
    check("Question not in documents gets a reply", r.status_code == 200, reply3[:120])
    check("A made-up conversation id starts a new conversation", conv3 not in (None, "made-up-id", conv1))

    section("Dashboard: conversations")
    convs = owner.get(f"/api/bots/{bot_id}/conversations").json()
    by_id = {c["id"]: c for c in convs}
    check("Dashboard lists both conversations", conv1 in by_id and conv3 in by_id, f"{len(convs)} conversations")
    if conv1 in by_id:
        check("Conversation shows first question and 4 messages",
              by_id[conv1]["first_question"] == q1 and by_id[conv1]["message_count"] == 4, str(by_id[conv1]))
    msgs = owner.get(f"/api/bots/{bot_id}/conversations/{conv1}").json()
    check("Opening a conversation shows the full transcript",
          [m["role"] for m in msgs] == ["user", "assistant", "user", "assistant"] and msgs[0]["content"] == q1)

    section("Dashboard: unanswered questions and stats")
    unanswered = owner.get(f"/api/bots/{bot_id}/unanswered").json()
    flagged = [u["question"] for u in unanswered]
    said_dont_know = any(p in reply3.lower() for p in ("don't know", "don’t know", "do not know"))
    if q3 in flagged:
        check("Bitcoin question appears under Unanswered", True)
    elif said_dont_know:
        check("Bot said it doesn't know, but the question is NOT under Unanswered", False, reply3[:120])
    else:
        check("Bot answered the Bitcoin question without saying 'I don't know', so it isn't flagged",
              None, reply3[:160])
    check("The Saturday question is not wrongly flagged as unanswered", q1 not in flagged, str(flagged))

    stats = owner.get(f"/api/bots/{bot_id}/stats").json()
    check("Stats: 2 conversations, 3 questions",
          stats["conversations"] == 2 and stats["last_7_days"] == 2 and stats["questions"] == 3, str(stats))
    check("Stats: unanswered count matches the list", stats["unanswered"] == len(unanswered), str(stats))

    from conversations import NOT_ANSWERED
    curly = "I don’t know, please contact QA Bakery."  # typographic apostrophe, common in LLM output
    check("Unanswered detection also catches “I don’t know” with a curly apostrophe",
          any(p in curly.lower() for p in NOT_ANSWERED), f"phrases checked: {NOT_ANSWERED}")

    section("Settings")
    r = owner.put(f"/api/bots/{bot_id}/settings",
                  json={"greeting": "Hello from QA!", "instructions": "Be brief.", "color": "#a72f4d"})
    check("Save greeting / instructions / color", r.status_code == 200, r.text)
    info = anon.get(f"/api/bots/{bot_id}").json()
    check("Widget sees new greeting and color", info["greeting"] == "Hello from QA!" and info["color"] == "#a72f4d", str(info))
    r = owner.put(f"/api/bots/{bot_id}/settings", json={"greeting": "", "instructions": "", "color": "red"})
    check("Invalid color is rejected (-> 422)", r.status_code == 422)

    section("Company isolation: another company can't see this bot's data")
    other, _, _ = new_account()
    for label, method, path in [
        ("conversations", "GET", f"/api/bots/{bot_id}/conversations"),
        ("one transcript", "GET", f"/api/bots/{bot_id}/conversations/{conv1}"),
        ("unanswered", "GET", f"/api/bots/{bot_id}/unanswered"),
        ("stats", "GET", f"/api/bots/{bot_id}/stats"),
        ("files", "GET", f"/api/bots/{bot_id}/files"),
        ("rebuild", "POST", f"/api/bots/{bot_id}/index"),
        ("settings", "PUT", f"/api/bots/{bot_id}/settings"),
        ("delete bot", "DELETE", f"/api/bots/{bot_id}"),
    ]:
        kwargs = {"json": {"greeting": "x", "instructions": "x", "color": "#000000"}} if method == "PUT" else {}
        code = other.request(method, path, **kwargs).status_code
        check(f"Other company blocked from {label} (-> 403)", code == 403, str(code))
    other.post("/api/logout")

    section("Removing a document")
    r = owner.delete(f"/api/bots/{bot_id}/files/prices.txt")
    check("Remove prices.txt", r.status_code == 204)
    check("Documents list now only has hours.txt", owner.get(f"/api/bots/{bot_id}/files").json() == ["hours.txt"])
    chunks_file = ROOT / "workspaces" / bot_id / "index" / "chunks.json"
    if chunks_file.exists():
        sources = {c["source"] for c in json.loads(chunks_file.read_text(encoding="utf-8"))}
        check("Removed document is gone from what the bot knows",
              None if "prices.txt" in sources else True,
              "prices.txt is still in the index until 'Build chatbot' is pressed again" if "prices.txt" in sources else "")

    section("Logout and cleanup")
    token = owner.cookies.get("session")
    owner.post("/api/logout")
    stolen = httpx.Client(base_url=BASE, cookies={"session": token})
    check("After logout the old session cookie no longer works", stolen.get("/api/me").status_code == 401)

    owner = httpx.Client(base_url=BASE, timeout=TIMEOUT)
    owner.post("/api/login", json={"email": email, "password": password})
    r = owner.delete(f"/api/bots/{bot_id}")
    check("Owner can delete the bot", r.status_code == 204, r.text)
    check("Deleted bot is gone (-> 404)", anon.get(f"/api/bots/{bot_id}").status_code == 404)
    check("Deleted bot's files are gone", not (ROOT / "workspaces" / bot_id).exists())
    db = sqlite3.connect(ROOT / "app.db")
    left = db.execute("SELECT COUNT(*) FROM conversations WHERE bot_id = ?", (bot_id,)).fetchone()[0]
    db.close()
    check("Deleted bot's conversations are gone from the database", left == 0, f"{left} left")


if __name__ == "__main__":
    try:
        main()
    except httpx.ConnectError:
        print(f"Can't reach {BASE}. Start the backend first: .venv/bin/uvicorn server:app --port 8000 --reload")
        sys.exit(2)
    passed = results.count(True)
    failed = results.count(False)
    warned = results.count(None)
    print(f"\n{passed} passed, {failed} failed, {warned} warnings")
    sys.exit(1 if failed else 0)
