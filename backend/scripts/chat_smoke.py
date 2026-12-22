"""End-to-end check of Genie over HTTP: SSE stream, MCP loopback, confirmation gate, persistence.

    python -m scripts.chat_smoke http://localhost:8000
Works with the real LLM or with scripts/fake_llm.py (see its docstring)."""
import json
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"


def chat(tok, message, conv=None):
    events = []
    with httpx.stream("POST", f"{BASE}/api/chat", json={"message": message, "conversation_id": conv},
                      headers={"Authorization": f"Bearer {tok}"}, timeout=90) as r:
        assert r.status_code == 200, r.read()
        assert r.headers["content-type"].startswith("text/event-stream")
        for line in r.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))
    return events


def show(events):
    for e in events:
        t = e["type"]
        if t == "tool_call":
            print("   >", e["name"], json.dumps(e["args"]))
        elif t == "tool_result":
            print("   <", e["name"], "OK" if e["ok"] else "ERR", e["summary"])
        elif t in ("text", "error"):
            print("  ", t.upper() + ":", (e.get("text") or e.get("message")).replace("\n", " | "))


tok = httpx.post(f"{BASE}/api/eval/token", json={"diet": "nonveg", "allergens": [], "city": "Hyderabad",
                                                "budget": 500}).json()["token"]
H = {"Authorization": f"Bearer {tok}"}

print("turn 1: order")
ev = chat(tok, "I want a dosa")
show(ev)
conv = ev[0]["id"]
assert ev[0]["type"] == "conversation"
assert any(e["type"] == "preview" for e in ev), "no preview shown"
assert any(e["type"] == "cart" for e in ev)
assert httpx.get(f"{BASE}/api/orders", headers=H).json() == [], "order placed before confirmation!"
assert ev[-1]["type"] == "done"

print("turn 2: yes")
ev = chat(tok, "yes", conv)
show(ev)
orders = httpx.get(f"{BASE}/api/orders", headers=H).json()
assert len(orders) == 1 and orders[0]["status"] == "PLACED", orders

hist = httpx.get(f"{BASE}/api/chat/{conv}", headers=H).json()
assert len(hist["messages"]) >= 4
print("history persisted:", len(hist["messages"]), "messages")

# another user cannot read or continue this conversation
tok2 = httpx.post(f"{BASE}/api/eval/token", json={"diet": "veg"}).json()["token"]
assert httpx.get(f"{BASE}/api/chat/{conv}", headers={"Authorization": f"Bearer {tok2}"}).status_code == 404
assert httpx.post(f"{BASE}/api/chat", json={"message": "hi"}).status_code == 401
print("CHAT SMOKE OK")
