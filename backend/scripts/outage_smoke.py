# Offline integration test. Only the model endpoint is simulated.
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import httpx

from scripts.browse_smoke import CASES, check
from scripts.run_evals import Oracle, stream_chat


class Provider(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.server.calls += 1
        if not self.server.quota_only and self.server.calls == 1:
            self.send_error(503, "simulated outage")
            return
        if self.server.quota_only or self.server.calls != 2:
            self.send_error(429, "simulated quota limit")
            return
        args = dict(dish_id="D0001", quantity=1)
        function = dict(name="add_to_cart", arguments=json.dumps(args))
        tool = dict(id="edit_one", type="function", function=function)
        message = dict(role="assistant", content=None, tool_calls=[tool])
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(dict(choices=[dict(message=message)])).encode())


def exercise(client, provider):
    base = str(client.base_url).rstrip("/")
    profile = dict(city="Bengaluru", diet="veg", allergens=["peanut"], budget=800)
    token = client.post("/api/eval/token", json=profile).raise_for_status().json()["token"]
    headers = {"Authorization": "Bearer " + token}

    def get(path):
        return client.get("/api/" + path, headers=headers).raise_for_status().json()

    check(client, Oracle("data"), *CASES[0])
    assert provider.calls == 1
    print("Pre-tool 503 recovered")
    conv = None
    for qty, text in enumerate(("add a Mysore Masala Dosa", "make it two"), 1):
        events, _ = stream_chat(client, base, token, text, conv)
        assert events[-1]["type"] == "done", events[-1].get("message")
        conv = next(e["id"] for e in events if e["type"] == "conversation")
        if qty == 1:
            assert events[-1]["recovered_preview"] and provider.calls == 3
        preview, = [e["preview"] for e in events if e["type"] == "preview"]
        assert preview["items"][0]["quantity"] == qty and "confirmation_id" not in preview
        item, = get("cart")["items"]
        assert item["dish_id"] == "D0001" and item["quantity"] == qty
        assert not get("orders")
    print("Recovered one edit, changed quantity to two and placed no order")
    for _ in range(2):
        events, _ = stream_chat(client, base, token, "yes", conv)
        assert events[-1]["type"] == "done"
        order, = get("orders")
        line, = order["items"]
        assert line["dish_id"] == "D0001" and line["quantity"] == 2
        assert order["total"] == preview["total"]
    print("Two confirmations produced one matching order")
    oracle = Oracle("data")
    for case in CASES:
        check(client, oracle, *case)
    subprocess.run([sys.executable, "-m", "pytest", "-q", "scripts/scenarios.py"],
                   env=dict(os.environ, SCENARIO_BASE=base), check=True)
    assert provider.calls == 3, "Provider was called again during cooldown"
    print("Verified six browsing cases during cooldown")


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--quota-replay", metavar="DIR", help="Run all official intents with a local 429 provider")
    args = parser.parse_args()
    base = "http://127.0.0.1:8158"
    with HTTPServer(("127.0.0.1", 0), Provider) as provider, tempfile.TemporaryDirectory() as tmp:
        provider.calls = 0
        provider.quota_only = bool(args.quota_replay)
        threading.Thread(target=provider.serve_forever, daemon=True).start()
        env = dict(os.environ, DATABASE_URL=f"sqlite:///{tmp}/test.db", GENIE_MODE="auto",
                   LLM_BASE_URL=f"http://127.0.0.1:{provider.server_port}", LLM_API_KEY="dummy",
                   MCP_INTERNAL_URL=base + "/mcp", ENABLE_EVAL_TOKEN="1", PORT="8158")
        subprocess.run([sys.executable, "-m", "scripts.bootstrap"], env=env, check=True)
        cmd = [sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8158", "--log-level", "warning"]
        with subprocess.Popen(cmd, env=env) as server, httpx.Client(base_url=base, timeout=10) as client:
            try:
                for _ in range(100):
                    assert server.poll() is None, "Test server exited"
                    try:
                        client.get("/health").raise_for_status()
                        break
                    except httpx.ConnectError:
                        time.sleep(0.2)
                else:
                    raise RuntimeError("Test server startup timed out")
                if args.quota_replay:
                    subprocess.run([sys.executable, "-m", "scripts.run_evals", "--base", base,
                                    "--out", args.quota_replay], env=env, check=True)
                    print("Simulated 429 responses", provider.calls)
                    assert provider.calls > 0
                    subprocess.run([sys.executable, "-m", "scripts.check_replay",
                                    os.path.join(args.quota_replay, "results.json")], env=env, check=True)
                else:
                    exercise(client, provider)
            finally:
                server.terminate()
                provider.shutdown()


if __name__ == "__main__":
    main()
