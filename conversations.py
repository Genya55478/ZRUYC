import secrets
from db import connect


def start_conversation(bot_id):
    conversation_id = secrets.token_urlsafe(16)
    conn=connect()
    try:
        with conn:
            conn.execute(
                "INSERT INTO conversations (id, bot_id) VALUES (?,?)",
                (conversation_id, bot_id),
            )
    finally:
        conn.close()
    return conversation_id

def add_message(conversation_id, role, content):
    conn = connect()
    try:
        with conn:
            cursor = conn.execute(
                "INSERT INTO messages (conversation_id, role, content) VALUES (?,?,?)",
                (conversation_id, role, content),
            )
    finally:
        conn.close()
    return cursor.lastrowid



def save_feedback(conversation_id, message_id, rating, comment):
    conn = connect()
    try:
        row = conn.execute(
            "SELECT id FROM messages WHERE id = ? AND conversation_id = ? AND role = 'assistant'",
            (message_id, conversation_id)
        ).fetchone()
        if row is None:
            return False
        with conn:
            conn.execute(
                "INSERT INTO feedback (message_id, rating, comment) VALUES (?,?,?) "
                "ON CONFLICT(message_id) DO UPDATE SET rating = excluded.rating, "
                "comment = excluded.comment, created_at = CURRENT_TIMESTAMP",
                (message_id, rating, comment),
            )
    finally:
        conn.close()
    return True











def conversation_bot(conversation_id):
    conn = connect()
    try:
        row = conn.execute(
            "SELECT bot_id FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
    finally:
        conn.close()
    return row["bot_id"] if row else None


def list_conversations(bot_id):
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT id, created_at, "
            "(SELECT COUNT(*) FROM messages WHERE conversation_id = conversations.id) AS message_count, "
            "(SELECT content FROM messages WHERE conversation_id = conversations.id ORDER BY id LIMIT 1) AS first_question "
            "FROM conversations WHERE bot_id = ? ORDER BY created_at DESC",
            (bot_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


def get_messages(conversation_id):
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY id",
            (conversation_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]


NOT_ANSWERED = ("don't know", "do not know")


def unanswered_questions(bot_id):
    conn=connect()
    try:
        rows = conn.execute(
            "SELECT messages.conversation_id, messages.role, messages.content, messages.created_at "
            "FROM messages JOIN conversations ON conversations.id = messages.conversation_id "
            "WHERE conversations.bot_id = ? ORDER BY messages.id",
            (bot_id,),
        ).fetchall()
    finally:
        conn.close()

    result = []
    last_question = {}
    for row in rows:
        if row["role"] == "user":
            last_question[row["conversation_id"]] = row["content"]
        elif any(phrase in row["content"].lower() for phrase in NOT_ANSWERED):
            result.append({
                "question": last_question.get(row["conversation_id"], ""),
                "answer": row["content"],
                "created_at": row["created_at"],
                "conversation_id":row["conversation_id"],
            })
    result.reverse()
    return result




def bot_stats(bot_id):
    conn = connect()
    try:
        row = conn.execute(
            "SELECT "
            "(SELECT COUNT(*) FROM conversations WHERE bot_id = ?) AS conversations, "
            "(SELECT COUNT(*) FROM conversations WHERE bot_id = ? "
            "AND created_at >= datetime('now','-7 days')) AS last_7_days, "
            "(SELECT COUNT(*) FROM messages JOIN conversations ON conversations.id = messages.conversation_id "
            "WHERE conversations.bot_id = ? AND messages.role = 'user') AS questions",
            (bot_id, bot_id, bot_id),
        ).fetchone()
    finally:
        conn.close()
    stats = dict(row)
    stats["unanswered"] = len(unanswered_questions(bot_id))
    return stats


def list_feedback(bot_id):
    conn = connect()
    try:
        rows = conn.execute(
            "SELECT feedback.rating, feedback.comment, feedback.created_at, "
            "messages.content AS answer, messages.conversation_id, "
            "(SELECT q.content FROM messages AS q "
            "WHERE q.conversation_id = messages.conversation_id "
            "AND q.role = 'user' AND q.id < messages.id "
            "ORDER BY q.id DESC LIMIT 1) AS question "
            "FROM feedback "
            "JOIN messages ON messages.id = feedback.message_id "
            "JOIN conversations ON conversations.id = messages.conversation_id "
            "WHERE conversations.bot_id = ? "
            "ORDER BY feedback.created_at DESC",
            (bot_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(row) for row in rows]