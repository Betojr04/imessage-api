# imessage-api/server.py
"""
Main entry point for the iMessage API.
Starts FastAPI, exposes routes, and launches realtime polling.
"""

import logging
from fastapi import FastAPI
from routes import conversations, messages, webhooks, send, incoming
from routes.realtime import start_realtime

app = FastAPI(title="iMessage API")

# Register routers
app.include_router(
    conversations.router, prefix="/conversations", tags=["conversations"]
)
app.include_router(webhooks.router)
app.include_router(messages.router, prefix="/messages", tags=["messages"])
app.include_router(send.router)
app.include_router(incoming.router)


@app.get("/")
def root():
    return {"status": "ok", "message": "iMessage API is running"}


# Start realtime polling when app launches
@app.on_event("startup")
def startup_event():
    logging.info("🚀 Starting iMessage API with realtime polling enabled")
    start_realtime()
