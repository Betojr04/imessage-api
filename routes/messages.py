from fastapi import APIRouter
from db.chatdb import get_messages
from routes.webhooks import trigger_webhook  # ✅ import this

router = APIRouter()


@router.get("/conversations/{chat_id}/messages")
def messages(chat_id: int, limit: int = 50):
    msgs = get_messages(chat_id, limit)

    # ✅ trigger webhook for testing (send last message if exists)
    if msgs:
        trigger_webhook(msgs[0])

    return {"messages": msgs}
