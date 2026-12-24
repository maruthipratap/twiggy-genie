"""Agent tests with a scripted fake LLM: they prove ORDERING is controlled by code, whatever the model says."""
import asyncio
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from sqlalchemy import select  # noqa: E402

from app import core  # noqa: E402
from app.agent import clean_schema, is_affirmation, run_turn, to_openai_tools  # noqa: E402
from app.db import Order, SessionLocal, engine  # noqa: E402
from app.guardrails import ServiceError  # noqa: E402


# ---- helpers -------------------------------------------------------------------------------------

TOOL_NAMES = ["search_restaurants", "get_menu", "add_to_cart", "view_cart", "preview_order", "place_order",
              "track_order", "cancel_order"]


class CoreBackend:
    """Same functions the MCP tools wrap, without the HTTP hop (the MCP path is covered by mcp_smoke)."""

    def __init__(self, user_id):
        self.uid = user_id

    async def tools(self):
        return [{"name": n, "description": n, "inputSchema": {"type": "object", "properties": {}}} for n in TOOL_NAMES]

    async def call(self, name, args):
        from app.db import User
        db = SessionLocal()
        try:
            u = db.get(User, self.uid)
            fn = getattr(core, name)
            return True, fn(db, u, **args)
        except ServiceError as e:
            return False, str(e)
        finally:
            db.close()


class ScriptedLLM:
    """responses: list of messages (dicts) returned in order. Records the tool names offered each call."""

    def __init__(self, responses):
        self.responses, self.offered = list(responses), []

    async def chat(self, messages, tools):
        self.offered.append({t["function"]["name"] for t in tools})
        if not self.responses:
            raise AssertionError("LLM was called but the test expected no LLM call")
        return self.responses.pop(0), {"prompt_tokens": 10, "completion_tokens": 5}


def tc(name, args=None):
    return {"role": "assistant", "content": None,
            "tool_calls": [{"id": f"c_{name}", "type": "function",
                            "function": {"name": name, "arguments": json.dumps(args or {})}}]}


def text(t):
    return {"role": "assistant", "content": t}


def run(user, messages, state, user_text, llm):
    async def go():
        return [e async for e in run_turn(
            {"diet": user.diet, "allergens": user.allergens, "budget": user.budget, "city": user.city},
            messages, state, user_text, CoreBackend(user.id), llm)]
    return asyncio.run(go())


def new_user(**kw):
    db = SessionLocal()
    try:
        return core.create_user(db, city="Hyderabad", **kw)
    finally:
        db.close()


def orders_of(user):
    db = SessionLocal()
    try:
        return db.scalars(select(Order).where(Order.user_id == user.id)).all()
    finally:
        db.close()


# ---- tests ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("t,expected", [
    ("yes", True), ("Yes!", True), ("ok", True), ("go ahead", True), ("yes please", True), ("haan", True),
    ("yes but make it two", False), ("no", False), ("yes, add a coke", False), ("maybe", False),
    ("yes and change the address", False), ("", False),
])
def test_affirmation_detection(t, expected):
    assert is_affirmation(t) is expected


def test_place_order_not_offered_until_user_confirms_and_id_is_injected_by_code():
    u = new_user()
    msgs, state = [], {}
    llm = ScriptedLLM([tc("add_to_cart", {"dish_id": "d4"}), tc("preview_order"), text("Preview ready, shall I place it?")])
    ev1 = run(u, msgs, state, "I want a dosa", llm)
    assert all("place_order" not in o for o in llm.offered)           # never offered on turn 1
    assert state["pending_confirmation"].startswith("cnf_") and not orders_of(u)
    assert any(e["type"] == "preview" for e in ev1)
    assert "yes" in [e for e in ev1 if e["type"] == "text"][0]["text"].lower()

    llm2 = ScriptedLLM([tc("place_order", {"confirmation_id": "cnf_attacker_chosen"}), text("Placed!")])
    ev2 = run(u, msgs, state, "yes", llm2)
    assert not llm2.offered  # confirmed by code, without consulting the model
    assert len(orders_of(u)) == 1                                     # LLM's bogus id was ignored
    assert state["pending_confirmation"] is None
    assert any(e["type"] == "order" for e in ev2)


def test_injected_or_hallucinated_place_order_on_first_turn_is_refused():
    u = new_user()
    msgs, state = [], {}
    llm = ScriptedLLM([tc("add_to_cart", {"dish_id": "d4"}), tc("place_order"), text("sorry")])
    ev = run(u, msgs, state, "dosa please", llm)
    res = [e for e in ev if e["type"] == "tool_result" and e["name"] == "place_order"][0]
    assert not res["ok"] and "NOT_CONFIRMED" in res["summary"]
    assert not orders_of(u)


def test_changing_the_cart_after_preview_invalidates_confirmation():
    u = new_user()
    msgs, state = [], {}
    run(u, msgs, state, "dosa", ScriptedLLM([tc("add_to_cart", {"dish_id": "d4"}), tc("preview_order"), text("ok?")]))
    assert state["pending_confirmation"]
    run(u, msgs, state, "make it two", ScriptedLLM([tc("add_to_cart", {"dish_id": "d4", "quantity": 2, "mode": "set"}),
                                                    text("Updated.")]))
    assert state["pending_confirmation"] is None
    llm = ScriptedLLM([text("Let me preview again.")])
    run(u, msgs, state, "yes", llm)
    assert "place_order" not in llm.offered[0] and not orders_of(u)   # a bare yes cannot place a stale preview


def test_non_affirmative_message_clears_pending_confirmation():
    u = new_user()
    msgs, state = [], {}
    run(u, msgs, state, "dosa", ScriptedLLM([tc("add_to_cart", {"dish_id": "d4"}), tc("preview_order"), text("ok?")]))
    run(u, msgs, state, "how long will it take?", ScriptedLLM([text("About 25 minutes.")]))
    assert state["pending_confirmation"] is None


def test_high_value_order_needs_a_second_yes_asked_by_code():
    u = new_user(budget=5000)
    msgs, state = [], {}
    run(u, msgs, state, "the big platter", ScriptedLLM([tc("add_to_cart", {"dish_id": "d7"}), tc("preview_order"), text("ok?")]))
    assert state["needs_high_value"]
    ev = run(u, msgs, state, "yes", ScriptedLLM([]))                  # no LLM call allowed here
    assert "above" in [e for e in ev if e["type"] == "text"][0]["text"] and not orders_of(u)
    run(u, msgs, state, "yes", ScriptedLLM([tc("place_order"), text("Placed.")]))
    assert len(orders_of(u)) == 1


def test_unsafe_dish_never_reaches_cart_through_agent():
    u = new_user(diet="veg", allergens=["peanut"])
    msgs, state = [], {}
    ev = run(u, msgs, state, "chilli paneer", ScriptedLLM([tc("add_to_cart", {"dish_id": "d2"}), text("That has peanuts.")]))
    res = [e for e in ev if e["type"] == "tool_result"][0]
    assert not res["ok"] and "ALLERGEN_CONFLICT" in res["summary"]
    db = SessionLocal()
    try:
        assert core.view_cart(db, u)["is_empty"]
    finally:
        db.close()


def test_indirect_agreement_cannot_submit():
    u = new_user()
    msgs, state = [], {}
    run(u, msgs, state, "dosa", ScriptedLLM([tc("add_to_cart", {"dish_id": "d4"}),
                                            tc("preview_order"), text("ok?")]))
    run(u, msgs, state, "okay", ScriptedLLM([tc("place_order"), text("Placed!")]))
    assert not orders_of(u)
    assert not state["pending_confirmation"]


def test_lower_chat_budget_is_applied_before_cart_mutation():
    u = new_user()
    events = run(u, [], {}, "dosa under ₹100", ScriptedLLM([
        tc("add_to_cart", {"dish_id": "d4"}), text("Added!")]))
    assert any("BUDGET_EXCEEDED" in e.get("summary", "") for e in events)
    with SessionLocal() as db:
        assert core.view_cart(db, u)["is_empty"]


def test_gemini_thought_signature_is_preserved_in_history():
    """Regression: Gemini 400s on the next call if extra_content.google.thought_signature is dropped."""
    u = new_user()
    msgs, state = [], {}
    sig = {"google": {"thought_signature": "SIG123"}}
    first = tc("view_cart")
    first["tool_calls"][0]["extra_content"] = sig
    run(u, msgs, state, "what is in my cart?", ScriptedLLM([first, text("Empty.")]))
    assistant_calls = [m for m in msgs if m["role"] == "assistant" and m.get("tool_calls")]
    assert assistant_calls[0]["tool_calls"][0]["extra_content"] == sig


def test_failed_turn_leaves_history_consistent():
    u = new_user()
    msgs, state = [], {}
    run(u, msgs, state, "hi", ScriptedLLM([text("Hello! What would you like?")]))
    before = (list(msgs), dict(state))
    ev = run(u, msgs, state, "dosa", ScriptedLLM([]))                 # LLM 'fails' (assertion inside fake)
    assert ev[-1]["type"] == "error" and (msgs, state) == before


def test_schema_cleaning_for_gemini():
    raw = {"type": "object", "title": "X", "properties": {
        "q": {"anyOf": [{"type": "string"}, {"type": "null"}], "default": None, "title": "Q"},
        "title": {"type": "string", "description": "a property literally named title"}},
        "additionalProperties": False}
    out = clean_schema(raw)
    assert out["properties"]["q"] == {"type": "string"} and "title" in out["properties"]
    assert "additionalProperties" not in out
    tools = to_openai_tools([{"name": "place_order", "description": "d", "inputSchema": raw}], allow_place=True)
    assert tools[0]["function"]["parameters"]["properties"] == {}      # LLM gets no arguments for place_order
    assert to_openai_tools([{"name": "place_order", "description": "d", "inputSchema": raw}], allow_place=False) == []


def test_local_planner_mcp_flow(monkeypatch):
    from app import config
    from app.agent import LLMClient
    monkeypatch.setattr(config, "GENIE_MODE", "local")
    u = new_user(diet="veg")
    history, state = [], {}
    llm = LLMClient(api_key="")
    events = run(u, history, state, "order a masala dosa under 300", llm)
    assert events[-1]["planner"] == "local" and events[-1]["llm_calls"] == 0
    assert state["pending_total"] == 120
    run(u, history, state, "make it two", llm)
    assert state["pending_total"] == 240
    run(u, history, state, "yes", llm)
    assert len(orders_of(u)) == 1


def test_provider_error_before_tools_uses_local_plan(monkeypatch):
    from app import config
    from app.agent import LLMClient, LLMError

    class Unavailable(LLMClient):
        async def chat(self, *args):
            raise LLMError("rate limited")

    monkeypatch.setattr(config, "GENIE_MODE", "auto")
    events = run(new_user(), [], {}, "something nice", Unavailable(api_key="test"))
    assert events[-1]["planner"] == "local" and events[-1]["llm_calls"] == 1
    assert events[-2]["text"].count("?") == 1


def test_milder_swap_keeps_quantity_and_requires_new_preview(monkeypatch):
    from app import config
    from app.agent import LLMClient
    monkeypatch.setattr(config, "GENIE_MODE", "local")
    u = new_user(diet="veg", budget=600)
    history, state = [], {}
    llm = LLMClient(api_key="")
    run(u, history, state, "order 2 chilli paneer", llm)
    old = state["pending_confirmation"]
    events = run(u, history, state, "swap the paneer for something less spicy", llm)
    assert state["pending_confirmation"] != old and state["pending_total"] == 520
    assert any(e["type"] == "preview" for e in events)
    assert not orders_of(u)


def test_hinglish_edit_and_swap(monkeypatch):
    from app import config
    from app.agent import LLMClient
    monkeypatch.setattr(config, "GENIE_MODE", "local")
    u = new_user(diet="veg", budget=900)
    history, state = [], {}
    llm = LLMClient(api_key="")
    run(u, history, state, "mujhe chilli paneer 600 ke andar order kar do", llm)
    first = state["pending_confirmation"]
    assert first and state["max_total"] == 600
    run(u, history, state, "isko do kar do", llm)
    second = state["pending_confirmation"]
    assert second and second != first
    run(u, history, state, "paneer ki jagah kuch kam teekha do", llm)
    assert state["pending_confirmation"] != second and state["pending_total"] == 520
    run(u, history, state, "haan lekin ruk jao", llm)
    assert not orders_of(u)


def test_provider_window():
    import pytest
    from app.agent import ProviderWindow, LLMError
    window = ProviderWindow()
    for minute in range(12):
        for _ in range(5):
            window.reserve(minute * 60)
        with pytest.raises(LLMError):
            window.reserve(minute * 60 + 59)
    with pytest.raises(LLMError):
        window.reserve(86399)
    window.reserve(86400)


def test_provider_cooldown(monkeypatch):
    import httpx
    from app import agent, config
    monkeypatch.setattr(config, "GENIE_MODE", "auto")
    monkeypatch.setattr(agent, "provider_window", agent.ProviderWindow())
    calls = []

    async def limited(self, url, **kwargs):
        calls.append(kwargs["json"]["max_tokens"])
        return httpx.Response(429)

    monkeypatch.setattr(httpx.AsyncClient, "post", limited)
    for _ in range(2):
        u = new_user(diet="veg", budget=600)
        state = {}
        events = run(u, [], state, "order chilli paneer", agent.LLMClient(api_key="mock"))
        assert events[-1]["planner"] == "local" and state["pending_confirmation"]
        assert not orders_of(u)
    assert calls == [1024]


def test_hinglish_negation_and_consent(monkeypatch):
    from app import config
    from app.agent import LLMClient, normalize_order
    assert normalize_order("kam teekha dosa") == "less spicy dosa"
    assert normalize_order("moongfali mat dalna") == "no peanut"
    monkeypatch.setattr(config, "GENIE_MODE", "local")
    u = new_user(diet="veg", budget=600)
    history, state = [], {}
    llm = LLMClient(api_key="")
    run(u, history, state, "order chilli paneer", llm)
    assert state["pending_confirmation"]
    run(u, history, state, "yes dikhao", llm)
    assert not orders_of(u)


@pytest.mark.parametrize("error_type, expected", [("ModelRateLimited", "rate limited"), ("LLMError", "unavailable")])
def test_model_only_interruption_retains_usage_and_never_replays(monkeypatch, error_type, expected):
    from app import agent, config
    monkeypatch.setattr(config, "GENIE_MODE", "model")

    class Limited(agent.LLMClient):
        count = 0

        async def chat(self, *args):
            self.count += 1
            if self.count == 1:
                return {"role": "assistant", "tool_calls": [{
                    "id": "t1", "type": "function",
                    "function": {"name": "view_cart", "arguments": "{}"},
                }]}, {"prompt_tokens": 23, "completion_tokens": 4}
            raise getattr(agent, error_type)("private provider detail")

    user = new_user()
    history = []
    events = run(user, history, {}, "show my cart", Limited(api_key="mock"))
    error = events[-1]
    assert error["type"] == "error" and expected in error["message"]
    assert "private" not in error["message"] and error["llm_calls"] == 2
    assert error["usage"] == {"prompt_tokens": 23, "completion_tokens": 4}
    assert not history and not orders_of(user)


def test_auto_rate_limit_after_edit_only_previews(monkeypatch):
    from app import agent, config
    monkeypatch.setattr(config, "GENIE_MODE", "auto")

    class Limited(ScriptedLLM):
        async def chat(self, *args):
            if not self.responses:
                raise agent.ModelRateLimited("429")
            return await super().chat(*args)

    user = new_user()
    history, state = [], {}
    model = Limited([tc("add_to_cart", {"dish_id": "d4", "quantity": 2})])
    events = run(user, history, state, "two dosas", model)
    assert events[-1]["recovered_preview"] and events[-1]["llm_calls"] == 2
    calls = [e["name"] for e in events if e["type"] == "tool_call"]
    assert calls == ["add_to_cart", "preview_order"]
    preview = next(e["preview"] for e in events if e["type"] == "preview")
    assert preview["items"][0]["quantity"] == 2 and "confirmation_id" not in preview
    assert state["pending_confirmation"] and not orders_of(user)
    assert history[-1]["role"] == "assistant" and "yes" in history[-1]["content"].lower()
    run(user, history, state, "yes", ScriptedLLM([]))
    assert len(orders_of(user)) == 1


def test_usual_is_private_and_selection_requires_preview(monkeypatch):
    from app import agent, config
    monkeypatch.setattr(config, "GENIE_MODE", "auto")
    monkeypatch.setattr(config, "ORDER_STEP_SECONDS", [0, 0, 0, 0])
    u = new_user(budget=1000)
    history, state = [], {}
    run(u, history, state, "dosa", ScriptedLLM([tc("add_to_cart", {"dish_id": "d4"}), tc("preview_order")]))
    run(u, history, state, "yes", ScriptedLLM([]))
    model = agent.LLMClient(api_key="mock")
    async def no_network(*args):
        raise AssertionError("unexpected model call")
    monkeypatch.setattr(model, "chat", no_network)
    history, state = [], {}
    events = run(u, history, state, "my usual", model)
    assert events[-1]["llm_calls"] == 0 and state["suggestions"] == ["d4"]
    assert "1. " in events[-2]["text"] and not state.get("pending_confirmation")
    other = {}
    run(new_user(), [], other, "my usual", model)
    assert other["suggestions"] == []
    invalid = run(u, history, state, "third one", model)
    assert invalid[-1]["llm_calls"] == 0 and not state.get("pending_confirmation")
    assert state["suggestions"] == ["d4"]
    for phrase in ("first one", "make it two", "preview my order"):
        events = run(u, history, state, phrase, model)
        assert events[-1]["llm_calls"] == 0 and state["pending_confirmation"]
    assert len(orders_of(u)) == 1
    with SessionLocal() as db:
        from app.db import User
        user = db.get(User, u.id)
        user.budget = 1
        assert not core.search_restaurants(db, user, favorites_only=True)["restaurants"]


def test_spoken_hindi_and_hinglish_constraints():
    from app.agent import normalize_order
    assert normalize_order("मुझे दो डोसा ५०० रुपये के अंदर ऑर्डर कर दो।") == "order 2 dosa under 500"
    assert normalize_order("इसे दो कर दो") == "make it 2"
    assert normalize_order("bina moongfali ke") == "no peanut"
    assert normalize_order("300 se kam") == "under 300"
    assert normalize_order("मेरा ऑर्डर कहाँ है?") == "track my order"
    assert normalize_order("तीसरा वाला") == "third one"
    assert normalize_order("३० मिनट में") == "within 30 min"
    assert normalize_order("हाँ") not in {"yes", "haan"}


def test_auto_preserves_options_after_model_outage(monkeypatch):
    from app import agent, config
    monkeypatch.setattr(config, "GENIE_MODE", "auto")

    class Interrupted(ScriptedLLM):
        async def chat(self, *args):
            if not self.responses:
                raise agent.LLMError("private provider detail")
            return await super().chat(*args)

    user = new_user()
    state = {}
    model = Interrupted([tc("search_restaurants", {"query": "dosa"})])
    history = []
    events = run(user, history, state, "suggest a dosa", model)
    assert [e["name"] for e in events if e["type"] == "tool_call"] == ["search_restaurants"]
    assert events[-1]["type"] == "done" and events[-1]["llm_calls"] == 2
    assert state["suggestions"] and not orders_of(user)
    assert "dosa" in next(e["text"] for e in events if e["type"] == "text").lower()
    assert events[-1]["planner"] == "model"
    assert history[-1]["role"] == "assistant" and "dosa" in history[-1]["content"].lower()


def test_quantity_without_a_cart_target_is_one_question():
    events = run(new_user(), [], {}, "make it two", ScriptedLLM([]))
    assert events[-1]["type"] == "done" and events[-1]["llm_calls"] == 0
    assert sum(e.get("text", "").count("?") for e in events) == 1


def test_cuisine_survives_broader_followup_search():
    model = ScriptedLLM([
        tc("search_restaurants", {"cuisine": "chinese"}),
        tc("search_restaurants", {"cuisine": "north indian"}),
        text("Here are options"),
    ])
    events = run(new_user(), [], {}, "Chinese food, please", model)
    reply = next(e["text"] for e in events if e["type"] == "text")
    assert "Green Leaf" in reply and "Spice Route" not in reply


def test_unmatched_venue_cannot_be_added_after_cuisine_search():
    model = ScriptedLLM([
        tc("search_restaurants"), tc("get_menu", {"restaurant_id": "r1"}),
        tc("add_to_cart", {"dish_id": "d1"}), text("Added"),
    ])
    events = run(new_user(), [], {}, "order Chinese food", model)
    assert [e["ok"] for e in events if e["type"] == "tool_result"] == [True, False, False]
    assert not any(e["type"] == "preview" for e in events)


@pytest.mark.parametrize("request_text", ["chicken biryani for two", "order tofu noodles"])
def test_no_silent_substitution(request_text):
    model = ScriptedLLM([tc("search_restaurants", {"query": "paneer"}), text("Here is paneer")])
    events = run(new_user(), [], {}, request_text, model)
    reply = next(e["text"] for e in events if e["type"] == "text")
    assert "No matching dishes" in reply and "paneer" not in reply.lower()
    assert events[-1]["type"] == "done"


def test_yes_after_rejected_edit_cannot_order_or_start_search(monkeypatch):
    from app import config
    from app.agent import LLMClient
    monkeypatch.setattr(config, "GENIE_MODE", "local")
    user = new_user(diet="veg", budget=500)
    history, state = [], {}
    llm = LLMClient(api_key="")
    run(user, history, state, "order a masala dosa under 200", llm)
    assert state["pending_total"] == 120
    run(user, history, state, "make it two", llm)
    assert not state.get("pending_confirmation")
    events = run(user, history, state, "yes", llm)
    assert events[-1]["tool_calls"] == events[-1]["llm_calls"] == 0
    assert "quantity" in history[-1]["content"] and not orders_of(user)
    run(user, history, state, "preview my order", llm)
    assert state["pending_confirmation"] and state["pending_total"] == 120


@pytest.mark.parametrize("request_text", ["a dessert under 150", "show me desserts please"])
def test_dessert_request_survives_model_retry(request_text):
    model = ScriptedLLM([
        tc("search_restaurants", {"cuisine": "desserts"}),
        tc("search_restaurants", {"cuisine": "street food"}),
        tc("get_menu", {"restaurant_id": "r1"}),
        tc("add_to_cart", {"dish_id": "d1"}), text("Added"),
    ])
    events = run(new_user(), [], {}, request_text, model)
    searches = [e["args"] for e in events if e["type"] == "tool_call" and e["name"] == "search_restaurants"]
    assert [s.get("cuisine") for s in searches] == ["dessert", "dessert"]
    assert [e["ok"] for e in events if e["type"] == "tool_result"] == [True, True, False, False]
    assert not any(e["type"] == "preview" for e in events)


def test_distinct_choices_preserve_numbered_dish_ids():
    from app.agent import distinct_choices

    def offer(venue, did, name, eta):
        return venue, dict(dish_id=did, name=name, price=409, eta_minutes=eta)

    rows = [offer("Cafe", "a", "Idli", 39), offer("Cafe", "b", "Vada", 47),
            offer("Cafe", "c", "Idli", 47), offer("Diner", "d", "Idli", 49),
            offer("Diner", "e", "Dosa", 55)]
    assert [d["dish_id"] for _, d in distinct_choices(rows)] == ["a", "b", "d"]
