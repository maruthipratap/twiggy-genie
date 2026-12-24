"""Run against a local demo with ORDER_STEP_SECONDS=3,3,3,3 and GENIE_MODE=local."""
import json
import sys

import httpx

from scripts.run_evals import stream_chat


def check(base, lifecycle_only=False):
    with httpx.Client(timeout=150 if lifecycle_only else 20) as client:
        def account():
            profile = dict(city="Bengaluru", diet="veg", allergens=["peanut"], budget=900)
            return client.post(base + "/api/eval/token", json=profile).raise_for_status().json()["token"]

        token, other = account(), account()
        headers = {"Authorization": "Bearer " + token}
        client.post(base + "/api/cart/items", headers=headers,
                    json={"dish_id": "D0001", "quantity": 1}).raise_for_status()
        preview = client.post(base + "/api/orders/preview", headers=headers).raise_for_status().json()
        order = client.post(base + "/api/orders", headers=headers,
                            json={"confirmation_id": preview["confirmation_id"]}).raise_for_status().json()
        url = base + "/api/orders/" + order["order_id"] + "/events"
        assert client.get(url).status_code == 401
        assert client.get(url, headers={"Authorization": "Bearer " + other}).status_code == 404
        statuses = []
        with client.stream("GET", url, headers=headers) as response:
            assert response.headers["content-type"].startswith("text/event-stream")
            for line in response.iter_lines():
                if line.startswith("data: "):
                    event = json.loads(line[6:])
                    assert event["order_id"] == order["order_id"]
                    statuses.append(event["status"])
                    print(event["status"], flush=True)
        assert statuses == ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
        if lifecycle_only:
            return
        for user in (other, token):
            events, _ = stream_chat(client, base, user, "my usual")
            assert events[-1]["llm_calls"] == 0
            text = events[-2]["text"]
            assert (order["items"][0]["name"] in text) == (user == token), text
        conv = next(e["id"] for e in events if e["type"] == "conversation")
        for phrase, qty in [("first one", 1), ("make it two", 2)]:
            events, _ = stream_chat(client, base, token, phrase, conv)
            assert events[-1]["llm_calls"] == 0
            item = next(e["preview"] for e in events if e["type"] == "preview")["items"][0]
            assert item["dish_id"] == "D0001" and item["quantity"] == qty
        assert len(client.get(base + "/api/orders", headers=headers).json()) == 1
        print("Private delivery stream and repeat suggestions passed")


if __name__ == "__main__":
    check(sys.argv[1], lifecycle_only="--lifecycle-only" in sys.argv[2:])
