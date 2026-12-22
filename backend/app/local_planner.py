"""Small, stateless food-request parser for provider outages.

Inputs are a user message, saved profile, current cart and results from the same
MCP session. There is no catalogue, database or evaluation file access here.
"""

import json
import re

from .guardrails import norm_allergen


def call(name, **args):
    return {"tool_calls": [{"function": {"name": name, "arguments": json.dumps(args)}}]}


def reply(text):
    return {"content": text}


def plan(text, profile, cart, cap, previous):
    text = text.lower().strip(" .!?")
    if previous:
        name, ok, data = previous
        if not ok:
            return reply("")
        if name == "add_to_cart":
            return call("preview_order")
        if name != "search_restaurants":
            return reply("")

    items = cart["items"]
    if re.search(r"\b(track|status)\b", text):
        return call("track_order")
    if re.fullmatch(
        r"(?:show|view|review|preview)(?: my| the)? (cart|order)( and preview my order)?",
        text,
    ):
        return call(
            "preview_order" if "preview" in text or "review" in text else "view_cart"
        )
    if re.search(r"\b(cancel|delete|swap|replace|remove|don't|do not|except)\b", text):
        return reply(
            "Please specify a new dish or review the cart. Complex edits need the online assistant."
        )

    words = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    number = re.search(
        r"(?:^|for |order |make it |add )(\d+|one|two|three|four|five)\b", text
    )
    qty = int(words.get(number[1], number[1])) if number else 1
    if not 1 <= qty <= 20:
        return reply("How many portions would you like, from 1 to 20?")
    if text.startswith("make it "):
        if not number or len(items) != 1:
            return reply("Which dish should I change?")
        return call(
            "add_to_cart", dish_id=items[0]["dish_id"], mode="set", quantity=qty
        )

    if previous:
        choices = [d for r in data["restaurants"] for d in r["matching_dishes"]]
        if (
            not choices
            or not text.startswith("order ")
            and re.search(r"\b(show|suggest|recommend|options|browse|find)\b", text)
            and "add" not in text
        ):
            return reply("")
        return call("add_to_cart", dish_id=choices[0]["dish_id"], quantity=qty)

    if re.search(r"\bjain\b", text) and profile["diet"] != "jain":
        return reply("Please set your diet to Jain in preferences before ordering.")
    avoid = re.findall(
        r"(?:without|no|allergic to|avoid) ([a-z_]+)|([a-z_]+)[ -]free\b", text
    )
    saved = {norm_allergen(a) for a in profile["allergens"]}
    if any(norm_allergen(a or b) not in saved for a, b in avoid):
        return reply("Please save the new restriction in your profile before ordering.")

    remaining = cap - sum(i["line_total"] for i in items)
    if remaining <= 0:
        return reply(
            "That exceeds the remaining budget. Would you like to review the cart?"
        )
    filters = {"max_price": remaining / qty, "limit": 25}
    eta = re.search(r"\b(\d+)\s*min", text)
    if eta:
        filters["max_eta_minutes"] = int(eta[1])
    if re.search(r"\b(light|mild|less spicy|not spicy)\b", text):
        filters["max_spice"] = 2
    elif "spicy" in text:
        filters["min_spice"] = 3
    if re.search(r"\b(vegetarian|veg|jain)\b", text):
        filters["veg_only"] = True
    cuisine = re.search(
        r"\b(chinese|south indian|north indian|street food|healthy|seafood|desserts?)\b",
        text,
    )
    if cuisine:
        filters["cuisine"] = cuisine[1]

    # Keep unrecognized words as a literal query instead of ordering an unrelated item.
    query = re.sub(
        r"\b(?:under|below|within|up to|budget(?: of)?|max)\s*(?:rs\.?|₹|inr)?\s*[\d,.]+",
        " ",
        text,
    )
    query = re.sub(r"(?:in|within)?\s*\d+\s*min(?:utes?|s)?\b", " ", query)
    query = re.sub(
        r"(?:without|no|allergic to|avoid) [a-z_]+|[a-z_]+[ -]free\b", " ", query
    )
    query = re.sub(
        r"\b(?:for the office|for (?:\d+|one|two|three|four|five)|less spicy|not spicy|i am|i want|get me|show me|order|something|please|a|an|the|food|lunch|breakfast|dinner|meal|veg|vegetarian|jain|spicy|light|mild|that|arrives|in|add|find|suggest|recommend|options|browse|from)\b",
        " ",
        query,
    )
    if cuisine:
        query = query.replace(cuisine[1], " ")
    query = re.sub(r"^\s*\d+\s+", "", query)
    query = " ".join(query.replace(",", " ").split())
    if query in ("nice", "good", "anything", "tasty") or (
        not query and len(filters) == 2
    ):
        return reply("What dish or cuisine would you like?")
    restaurant = re.search(r"\bfrom\s+([^,]+)", text)
    if restaurant:
        query = restaurant[1].strip()
    if query:
        filters["query"] = re.sub(
            r"(biryanis|dosas|rolls|parathas)$", lambda m: m[0][:-1], query
        )
    return call("search_restaurants", **filters)
