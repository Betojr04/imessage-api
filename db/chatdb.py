import os
import sqlite3
from typing import List, Dict
import re

# Path to iMessage DB
CHAT_DB = os.path.expanduser("~/Library/Messages/chat.db")


def get_connection():
    return sqlite3.connect(CHAT_DB)


def get_conversations() -> List[Dict]:
    conn = get_connection()
    cursor = conn.cursor()
    query = """
    SELECT
        chat.ROWID AS chat_id,
        chat.guid,
        chat.display_name,
        chat.chat_identifier
    FROM chat
    ORDER BY chat.ROWID DESC
    LIMIT 50
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()

    conversations = []
    for row in rows:
        conversations.append(
            {"chat_id": row[0], "guid": row[1], "name": row[2], "identifier": row[3]}
        )
    return conversations


def parse_attributed_body(blob: bytes) -> str | None:
    """Lightweight parser: just scan for text inside attributedBody."""
    if not blob:
        return None

    try:
        text = blob.decode("utf-8", errors="ignore")
        matches = re.findall(r"[ -~]{3,}", text)
        if matches:
            return " ".join(matches).strip()
    except Exception as e:
        print("⚠️ parse error:", e)

    return None


def get_messages(chat_id: int, limit: int = 50) -> List[Dict]:
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
    SELECT
        m.ROWID AS message_id,
        m.date,
        m.is_from_me,
        m.text,
        m.attributedBody,
        m.cache_has_attachments,
        a.filename AS attachment_path,
        a.mime_type AS attachment_type
    FROM message m
    JOIN chat_message_join cmj ON m.ROWID = cmj.message_id
    LEFT JOIN message_attachment_join maj ON m.ROWID = maj.message_id
    LEFT JOIN attachment a ON a.ROWID = maj.attachment_id
    WHERE cmj.chat_id = ?
    ORDER BY m.date DESC
    LIMIT ?
    """

    cursor.execute(query, (chat_id, limit))
    rows = cursor.fetchall()
    conn.close()

    messages = []
    for row in rows:
        text_value = row["text"]
        if not text_value and row["attributedBody"]:
            text_value = parse_attributed_body(row["attributedBody"])

        messages.append(
            {
                "message_id": row["message_id"],
                "date": row["date"],
                "from_me": bool(row["is_from_me"]),
                "text": text_value,
                "has_attachments": bool(row["cache_has_attachments"]),
                "attachment": (
                    {
                        "path": row["attachment_path"],
                        "type": row["attachment_type"],
                    }
                    if row["attachment_path"]
                    else None
                ),
            }
        )

    return messages
