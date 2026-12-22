"""A tiny scripted OpenAI-compatible server, so the whole Genie stack (SSE, MCP loopback, cart panel) can
be exercised without an API key or quota.

    uvicorn scripts.fake_llm:app --port 9000
    LLM_BASE_URL=http://127.0.0.1:9000 LLM_API_KEY=fake uvicorn app.main:app

It is NOT an agent: it adds dish D0001 whatever you ask, previews, and places on 'yes'. Dev tool only."""
import json
import os
import uuid

from fastapi import FastAPI, Request

app = FastAPI()
DISH = os.environ.get("FAKE_DISH", "D0001")


def call(name, args):
    return {"role": "assistant", "content": None, "tool_calls": [
        {"id": "call_" + uuid.uuid4().hex[:8], "type": "function",
         "function": {"name": name, "arguments": json.dumps(args)}}]}


@app.post("/chat/completions")
async def completions(req: Request):
    body = await req.json()
    msgs = [m for m in body["messages"] if m["role"] != "system"]
    last = msgs[-1]
    offered = {t["function"]["name"] for t in body.get("tools", [])}
    if last["role"] == "user":
        text = last["content"].strip().lower()
        if text in ("yes", "y", "ok") and "place_order" in offered:
            msg = call("place_order", {})
        elif "dosa" in text or "order" in text or "add" in text:
            msg = call("add_to_cart", {"dish_id": DISH, "quantity": 1})
        else:
            msg = {"role": "assistant", "content": "What would you like to eat today?"}
    elif last["role"] == "tool":
        name = last["name"]
        if name == "add_to_cart" and "error" not in last["content"]:
            msg = call("preview_order", {})
        elif name == "preview_order":
            msg = {"role": "assistant", "content": "Here is your preview. Shall I place it?"}
        elif name == "place_order":
            msg = {"role": "assistant", "content": "Done, your order is placed."}
        else:
            msg = {"role": "assistant", "content": "Sorry, I couldn't do that: " + last["content"][:150]}
    else:
        msg = {"role": "assistant", "content": "ok"}
    return {"choices": [{"message": msg}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}}
