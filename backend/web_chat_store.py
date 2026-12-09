"""Persistent storage for public website demo conversations.

This database intentionally stores only demo chat content and generated demo tickets.
It is separate from the college student database.
"""
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("WEB_CHAT_DB_PATH", str(BASE_DIR / "web_chat.db")))

def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

def init_store():
    with _connect() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS conversations (
            id TEXT PRIMARY KEY,
            started_at TEXT NOT NULL,
            last_message_at TEXT NOT NULL,
            message_count INTEGER NOT NULL DEFAULT 0,
            blocked_count INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user','assistant')),
            content TEXT NOT NULL,
            blocked INTEGER NOT NULL DEFAULT 0,
            topic TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id)
        );
        CREATE TABLE IF NOT EXISTS demo_tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id TEXT NOT NULL,
            issue TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL,
            FOREIGN KEY(conversation_id) REFERENCES conversations(id)
        );
        CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id);
        CREATE INDEX IF NOT EXISTS idx_conversations_last_message ON conversations(last_message_at);
        """)

def ensure_conversation(conversation_id: str):
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO conversations(id, started_at, last_message_at) VALUES(?,?,?)",
            (conversation_id, now, now)
        )

def add_message(conversation_id: str, role: str, content: str, blocked=False, topic=None):
    now = datetime.now(timezone.utc).isoformat()
    ensure_conversation(conversation_id)
    with _connect() as conn:
        conn.execute(
            "INSERT INTO messages(conversation_id, role, content, blocked, topic, created_at) VALUES(?,?,?,?,?,?)",
            (conversation_id, role, content, int(bool(blocked)), topic, now)
        )
        conn.execute(
            """UPDATE conversations SET last_message_at=?,
               message_count=message_count+1,
               blocked_count=blocked_count+? WHERE id=?""",
            (now, int(bool(blocked)), conversation_id)
        )

def create_demo_ticket(conversation_id: str, issue: str):
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO demo_tickets(conversation_id, issue, created_at) VALUES(?,?,?)",
            (conversation_id, issue, now)
        )
        return cur.lastrowid

def list_conversations(limit=100):
    with _connect() as conn:
        rows = conn.execute(
            """SELECT c.*, (SELECT content FROM messages m WHERE m.conversation_id=c.id
               ORDER BY m.id LIMIT 1) AS first_message,
               (SELECT COUNT(*) FROM demo_tickets t WHERE t.conversation_id=c.id) AS ticket_count
               FROM conversations c ORDER BY c.last_message_at DESC LIMIT ?""",
            (max(1, min(int(limit), 200)),)
        ).fetchall()
        return [dict(row) for row in rows]

def get_conversation(conversation_id: str):
    with _connect() as conn:
        row = conn.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
        if not row:
            return None
        messages = conn.execute(
            "SELECT role, content, blocked, topic, created_at FROM messages WHERE conversation_id=? ORDER BY id",
            (conversation_id,)
        ).fetchall()
        tickets = conn.execute(
            "SELECT id, issue, status, created_at FROM demo_tickets WHERE conversation_id=? ORDER BY id",
            (conversation_id,)
        ).fetchall()
        result = dict(row)
        result["messages"] = [dict(item) for item in messages]
        result["tickets"] = [dict(item) for item in tickets]
        return result

init_store()
