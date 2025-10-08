# imessage-api/routes/realtime.py
"""
Realtime message polling for iMessage API.
Polls the chat.db and forwards only valid new messages to the webhook listener.
"""

import time
import sqlite3
import httpx
import os
from threading import Thread
from dotenv import load_dotenv

# Load secrets from .env
load_dotenv()
DB_PATH = "/Users/albertovaltierrajr/Library/Messages/chat.db"
WEBHOOK_URL = "http://127.0.0.1:4000/new-message"
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "change-me")


def poll_for_new_messages():
    """Continuously poll the iMessage DB for new rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Start from the latest rowid instead of 0
    cur.execute("SELECT MAX(rowid) FROM message")
    last_rowid = cur.fetchone()[0] or 0

    while True:
        try:
            cur.execute(
                """
                SELECT
                    rowid,
                    text,
                    handle_id,
                    date,
                    is_from_me
                FROM message
                WHERE rowid > ?
                ORDER BY rowid ASC
                """,
                (last_rowid,),
            )
            rows = cur.fetchall()

            for row in rows:
                last_rowid = row["rowid"]

                # --- Filters ---
                if not row["text"]:  # ignore empty / attachments
                    continue
                # REMOVED: Don't filter out your own messages!
                # You WANT to text yourself and get AI responses

                # Get phone number from handle_id
                handle_cur = conn.cursor()
                handle_cur.execute("SELECT id FROM handle WHERE ROWID = ?", (row["handle_id"],))
                handle_result = handle_cur.fetchone()
                phone_number = handle_result[0] if handle_result else "unknown"

                data = {
                    "id": row["rowid"],
                    "text": row["text"],
                    "from": phone_number,
                    "handle_id": row["handle_id"],
                    "date": row["date"],
                    "is_from_me": bool(row["is_from_me"]),
                }

                # Send webhook event
                try:
                    httpx.post(
                        WEBHOOK_URL,
                        json=data,
                        headers={"X-Webhook-Secret": WEBHOOK_SECRET},
                        timeout=5,
                    )
                    print(f"✅ Sent webhook for message {row['rowid']} from {phone_number}")
                except Exception as e:
                    print(f"❌ Failed to send webhook: {e}")

        except Exception as e:
            print(f"⚠️ Polling error: {e}")

        time.sleep(2)


def start_realtime():
    """Run polling loop in a background thread on app startup."""
    t = Thread(target=poll_for_new_messages, daemon=True)
    t.start()


if __name__ == "__main__":
    print("🚀 Starting iMessage polling service...")
    poll_for_new_messages()
