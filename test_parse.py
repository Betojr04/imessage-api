import sqlite3, os
from db.chatdb import parse_attributed_body

CHAT_DB = os.path.expanduser("~/Library/Messages/chat.db")
conn = sqlite3.connect(CHAT_DB)
cursor = conn.cursor()

rowid = 275801  # change to any message_id you saw earlier
cursor.execute("SELECT attributedBody FROM message WHERE ROWID=?", (rowid,))
blob = cursor.fetchone()[0]

print(parse_attributed_body(blob))
