from fastapi import APIRouter
from db.chatdb import get_conversations

router = APIRouter()


@router.get("/conversations")
def conversations():
    return {"conversations": get_conversations()}
