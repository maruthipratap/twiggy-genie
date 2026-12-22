from __future__ import annotations

import json
from contextlib import asynccontextmanager

from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import core
from .api import router, service_error_handler
from .chat_api import router as chat_router
from .db import SessionLocal, init_db
from .guardrails import ServiceError
from .mcp_server import mcp


class MCPAuthMiddleware:
    """Pure-ASGI gate: /mcp requests without a valid bearer token get a real HTTP 401 (what MCP clients
    expect), before any MCP processing happens."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"].rstrip("/") == "/mcp" and scope["method"] != "OPTIONS":
            headers = {k.decode().lower(): v.decode() for k, v in scope["headers"]}
            auth = headers.get("authorization", "")
            token = auth[7:].strip() if auth.lower().startswith("bearer ") else None
            db = SessionLocal()
            try:
                ok = core.user_from_token(db, token) is not None
            finally:
                db.close()
            if not ok:
                body = json.dumps({"error": {"code": "UNAUTHENTICATED",
                                             "message": "Bearer token required. See README: POST /api/eval/token"}}).encode()
                await send({"type": "http.response.start", "status": 401, "headers": [
                    (b"content-type", b"application/json"), (b"www-authenticate", b'Bearer realm="twiggy"'),
                    (b"content-length", str(len(body)).encode())]})
                await send({"type": "http.response.body", "body": body})
                return
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Commerce API + MCP", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["Mcp-Session-Id"])
app.add_middleware(MCPAuthMiddleware)
app.add_exception_handler(ServiceError, service_error_handler)
app.include_router(router)
app.include_router(chat_router)


@app.get("/health")
def health():
    return {"ok": True}


web = Path(__file__).parent / "web"
app.mount("/assets", StaticFiles(directory=web), name="assets")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(web / "index.html")


# MCP endpoint at /mcp. Mounted last so the REST routes above win.
app.mount("/", mcp.streamable_http_app())
