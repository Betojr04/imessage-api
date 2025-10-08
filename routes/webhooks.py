from fastapi import APIRouter
from pydantic import BaseModel
import requests

router = APIRouter()

WEBHOOK_URL = None  # store globally for now


class WebhookRequest(BaseModel):
    url: str


@router.post("/set-webhook")
def set_webhook(data: WebhookRequest):
    global WEBHOOK_URL
    WEBHOOK_URL = data.url
    return {"success": True, "url": WEBHOOK_URL}


def trigger_webhook(message: dict):
    if WEBHOOK_URL:
        try:
            requests.post(WEBHOOK_URL, json=message, timeout=2)
        except Exception as e:
            print(f"Webhook failed: {e}")
