# imessage-api/routes/send.py
import subprocess
import logging
import os
from fastapi import APIRouter, Header, HTTPException, Depends
from pydantic import BaseModel
from dotenv import load_dotenv

# Load .env
load_dotenv()
API_KEY = os.getenv("IMESSAGE_API_KEY")
ALLOWED_NUMBERS = os.getenv("ALLOWED_NUMBERS", "").split(",")
SAFE_MODE = os.getenv("SAFE_MODE", "false").lower() == "true"

router = APIRouter()


class SendRequest(BaseModel):
    number: str
    text: str


# ✅ Normalize numbers into a consistent format
def normalize(number: str) -> str:
    """Remove spaces/dashes, normalize to +1XXXXXXXXXX for US numbers"""
    n = number.strip().replace(" ", "").replace("-", "")
    if n.startswith("+1"):
        return n
    if n.startswith("1") and len(n) == 11:
        return "+" + n
    if len(n) == 10:  # assume US number
        return "+1" + n
    return n


# Dependency: verify API key
def verify_key(x_api_key: str = Header(...)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")


@router.post("/send/", dependencies=[Depends(verify_key)])
async def send_message(req: SendRequest):
    # ✅ Normalize both incoming + allowed numbers
    norm = normalize(req.number)
    allowed_norm = [normalize(n) for n in ALLOWED_NUMBERS if n]

    logging.info(f"🔍 Allowed numbers at startup: {allowed_norm}")
    logging.info(f"➡️ Incoming number: {req.number} (normalized: {norm})")

    # ✅ Allowed number filtering
    if norm not in allowed_norm:
        logging.warning(
            f"🚫 Blocked attempt to send to {req.number} "
            f"(normalized {norm}, allowed {allowed_norm})."
        )
        return {"status": "blocked", "to": req.number}

    # ✅ Safe mode toggle
    if SAFE_MODE:
        logging.info(f"🛑 SAFE_MODE: would send to {norm}: {req.text}")
        return {"status": "dry-run", "to": norm, "text": req.text}

    logging.info(f"📤 Sending iMessage to {norm}: {req.text}")

    osa_cmd = f"""
    tell application "Messages"
        set targetService to 1st service whose service type = iMessage
        set targetBuddy to buddy "{norm}" of targetService
        send "{req.text}" to targetBuddy
    end tell
    """
    try:
        result = subprocess.run(
            ["osascript", "-e", osa_cmd], capture_output=True, text=True
        )
        logging.info(f"✅ AppleScript stdout: {result.stdout.strip()}")
        if result.stderr.strip():
            logging.error(f"⚠️ AppleScript stderr: {result.stderr.strip()}")

        return {"status": "success", "to": norm, "text": req.text}
    except Exception as e:
        logging.exception("❌ Failed to send iMessage")
        return {"status": "error", "error": str(e)}
