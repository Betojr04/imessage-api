# imessage-api/routes/incoming.py
import logging
import os
import httpx
from fastapi import APIRouter, Request, Header, HTTPException, Depends
from dotenv import load_dotenv
from pydantic import BaseModel

# Load .env
load_dotenv()
WEBHOOK_URL = os.getenv("WEBHOOK_URL")  # e.g., http://127.0.0.1:4000/new-message
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "change-me")
API_KEY = os.getenv("IMESSAGE_API_KEY")

router = APIRouter()


class IncomingMessage(BaseModel):
    id: str
    text: str | None = None
    from_: str
    is_from_me: bool = False


@router.post("/incoming/")
async def incoming_message(req: IncomingMessage, x_api_key: str = Header(...)):
    # ✅ Check API key
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")

    logging.info(f"📥 New incoming iMessage: {req.dict()}")

    # ✅ Forward to webhook (Daisy / 4000)
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                WEBHOOK_URL,
                headers={
                    "X-Webhook-Secret": WEBHOOK_SECRET,
                    "Content-Type": "application/json",
                },
                json={
                    "id": req.id,
                    "text": req.text,
                    "from": req.from_,
                    "is_from_me": req.is_from_me,
                },
                timeout=10,
            )
        logging.info(
            f"🔗 Forwarded to webhook {WEBHOOK_URL}: {resp.status_code} {resp.text}"
        )
        return {"status": "forwarded", "webhook_status": resp.status_code}
    except Exception as e:
        logging.error(f"❌ Failed to forward message: {e}")
        return {"status": "error", "error": str(e)}
