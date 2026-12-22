"""Genie chat endpoint: POST /api/chat streams Server-Sent Events (tool calls, tool results, cart, preview,
text). History and the agent's confirmation state are persisted per conversation."""
from __future__ import annotations

import json
import secrets
import time
from collections import defaultdict, deque
from typing import Optional

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from . import config, core
from .agent import LLMClient, McpToolBackend, run_turn
from .api import bearer
from .db import Conversation, SessionLocal, utcnow

router = APIRouter(prefix="/api")
_recent: dict[int, deque] = defaultdict(deque)  # user_id -> timestamps (simple in-memory rate limit)
llm = LLMClient()


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: Optional[str] = None


def _sse(ev: dict) -> str:
    return f"data: {json.dumps(ev, ensure_ascii=False)}\n\n"


def _rate_limited(user_id: int) -> bool:
    q, now = _recent[user_id], time.time()
    while q and now - q[0] > 600:
        q.popleft()
    if len(q) >= config.CHAT_TURNS_PER_10_MIN:
        return True
    q.append(now)
    return False


@router.post("/chat")
async def chat(body: ChatIn, authorization: Optional[str] = Header(None)):
    token = bearer(authorization)
    db = SessionLocal()
    user = core.user_from_token(db, token)
    if not user:
        db.close()
        raise HTTPException(401, detail={"code": "UNAUTHENTICATED", "message": "missing or invalid bearer token"})
    if _rate_limited(user.id):
        db.close()
        raise HTTPException(429, detail={"code": "RATE_LIMITED", "message": "too many messages, slow down a little"})

    conv = db.get(Conversation, body.conversation_id) if body.conversation_id else None
    if body.conversation_id and (not conv or conv.user_id != user.id):
        db.close()
        raise HTTPException(404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "unknown conversation"})
    if not conv:
        conv = Conversation(id="cv_" + secrets.token_hex(8), user_id=user.id, messages=[], state={})
        db.add(conv)
        db.commit()
    profile = {"diet": user.diet, "allergens": user.allergens or [], "budget": user.budget, "city": user.city}
    messages, state, conv_id = list(conv.messages or []), dict(conv.state or {}), conv.id
    db.close()

    async def gen():
        yield _sse({"type": "conversation", "id": conv_id})
        try:
            async with McpToolBackend(config.MCP_INTERNAL_URL, token) as backend:
                async for ev in run_turn(profile, messages, state, body.message, backend, llm):
                    yield _sse(ev)
        except Exception as e:  # MCP loopback failure etc.
            yield _sse({"type": "error", "message": "Agent unavailable. Check your order history before retrying."})
        finally:
            s = SessionLocal()
            try:
                row = s.get(Conversation, conv_id)
                row.messages, row.state, row.updated_at = messages, state, utcnow()
                s.commit()
            finally:
                s.close()

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/chat/{conversation_id}")
def chat_history(conversation_id: str, authorization: Optional[str] = Header(None)):
    db = SessionLocal()
    try:
        user = core.user_from_token(db, bearer(authorization))
        if not user:
            raise HTTPException(401, detail={"code": "UNAUTHENTICATED", "message": "missing or invalid bearer token"})
        conv = db.get(Conversation, conversation_id)
        if not conv or conv.user_id != user.id:
            raise HTTPException(404, detail={"code": "CONVERSATION_NOT_FOUND", "message": "unknown conversation"})
        visible = [{"role": m["role"], "content": m["content"]} for m in conv.messages
                   if m["role"] in ("user", "assistant") and m.get("content")]
        return {"conversation_id": conv.id, "messages": visible, "awaiting_confirmation": bool(conv.state.get("pending_confirmation"))}
    finally:
        db.close()
