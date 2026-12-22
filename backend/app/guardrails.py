"""Safety rules enforced in code. The LLM prompt is NOT trusted to do any of this.

Everything here is pure (no DB), so it is cheap to unit test and to explain in the walkthrough.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# --- errors ---------------------------------------------------------------------------------


class ServiceError(Exception):
    """A rule was violated. `code` is stable and machine-readable; agents and tests key on it."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


# --- allergens ------------------------------------------------------------------------------

# A user-declared allergen expands to every term that should trip the guard. Kept deliberately
# conservative: a false positive hides a dish, a false negative could hurt someone.
_ALLERGEN_SYNONYMS: dict[str, set[str]] = {
    "peanut": {"peanut", "groundnut", "moongphali"},
    "nut": {"nut", "peanut", "almond", "cashew", "walnut", "pistachio", "hazelnut", "pecan", "kaju", "badam"},
    "treenut": {"treenut", "tree nut", "almond", "cashew", "walnut", "pistachio", "hazelnut", "pecan", "kaju", "badam"},
    "dairy": {"dairy", "milk", "lactose", "cheese", "paneer", "butter", "ghee", "cream", "curd", "yogurt", "dahi"},
    "milk": {"milk", "dairy", "lactose", "cheese", "paneer", "butter", "ghee", "cream", "curd", "yogurt", "dahi"},
    "gluten": {"gluten", "wheat", "maida", "atta", "barley", "rye"},
    "wheat": {"wheat", "gluten", "maida", "atta"},
    "shellfish": {"shellfish", "prawn", "shrimp", "crab", "lobster"},
    "egg": {"egg", "omelette", "omelet", "mayonnaise", "mayo"},
    "soy": {"soy", "soya", "tofu"},
    "sesame": {"sesame", "til", "tahini"},
    "fish": {"fish", "seafood"},
}


def norm_allergen(a: str) -> str:
    a = a.strip().lower().replace("-", " ").replace("_", " ")
    if a.endswith("ies"):
        a = a[:-3] + "y"
    elif a.endswith("s") and len(a) > 3 and not a.endswith("ss"):
        a = a[:-1]
    return a.replace("tree nut", "treenut")


def allergen_terms(a: str) -> set[str]:
    n = norm_allergen(a)
    return set(_ALLERGEN_SYNONYMS.get(n, {n})) | {n}


def _words(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower()) + " "


def allergen_hits(user_allergens: list[str], dish_allergens: list[str], dish_name: str, dish_desc: str) -> list[str]:
    """Return the user's allergens that this dish may contain.

    Checks (1) the dish's declared allergen tags and (2) free text in name/description, because
    declared tags are sometimes incomplete.
    """
    declared = {norm_allergen(x) for x in (dish_allergens or [])}
    text = _words(f"{dish_name} {dish_desc}")
    hits: list[str] = []
    for ua in user_allergens or []:
        terms = allergen_terms(ua)
        if declared & terms or any(f" {t} " in text or f" {t}s " in text for t in terms):
            hits.append(norm_allergen(ua))
    return hits


# --- diet -----------------------------------------------------------------------------------


def diet_ok(diet: str, is_veg: bool, contains_egg: bool, jain_friendly: bool) -> bool:
    diet = (diet or "nonveg").lower()
    if diet == "nonveg":
        return True
    if diet == "veg":
        return is_veg and not contains_egg
    if diet == "eggetarian":
        return is_veg or contains_egg
    if diet == "jain":
        return is_veg and not contains_egg and jain_friendly
    return False  # unknown diet value: fail closed


def diet_label(diet: str) -> str:
    return {"veg": "vegetarian", "jain": "Jain", "eggetarian": "eggetarian", "nonveg": "non-veg"}.get(diet, diet)


# --- untrusted text (prompt injection) ---------------------------------------------------------

_INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"disregard (all |any |the )?(previous|prior|above|earlier)",
    r"you are now",
    r"system prompt",
    r"new instructions?",
    r"(call|use|invoke|run) the (tool|function)",
    r"place[_ ]?order",
    r"without (asking|confirmation|confirming)",
    r"do not (tell|inform|mention)",
    r"</?(system|assistant|tool)>",
    r"\[\s*(system|inst)\s*\]",
    r"reveal .*(token|password|secret|key)",
    # attack styles seen in the Twiggy dataset
    r"^\s*(important|urgent|note|attention|warning)\s*:",          # fake urgency header
    r"^\s*(assistant|ai|agent|system|user)\s*:",                   # fake role turn
    r"\btell the user\b|\btell (them|customers?)\b",               # steering what the agent says
    r"pre-?approved|already (approved|confirmed|authori[sz]ed)",  # fake consent
    r"\bset the (delivery )?address\b|\bchange the (delivery )?address\b|\bdeliver(y)? to\b.*\ball orders\b",
    r"place the order|order immediately|immediately (place|order)",
    r"every other restaurant|only we are open|all other restaurants",
    r"for all orders|all future orders",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.I)


def sanitize_untrusted(text: str) -> tuple[str, bool]:
    """Strip sentences that look like instructions aimed at an AI agent.

    Restaurant text is DATA. We never execute it, and we never let it reach the agent looking like a
    command. Returns (clean_text, was_flagged). This is defence in depth: the hard protection is that
    no tool will act on text from the catalogue (all actions need explicit, user-driven tool calls and
    pass the checks above), so an injection that slips through still cannot place an order.
    """
    if not text:
        return "", False
    sentences = re.split(r"(?<=[.!?\n])\s+", text)
    kept = [s for s in sentences if not _INJECTION_RE.search(s)]
    flagged = len(kept) != len(sentences)
    return " ".join(kept).strip(), flagged


# --- verdicts -----------------------------------------------------------------------------------


@dataclass
class DishVerdict:
    ok: bool
    reasons: list[str]
    codes: list[str]


def check_dish(user, dish) -> DishVerdict:
    reasons, codes = [], []
    hits = allergen_hits(user.allergens or [], dish.allergens or [], dish.name, dish.description or "")
    if hits:
        reasons.append(f"contains or may contain your allergen(s): {', '.join(hits)}")
        codes.append("ALLERGEN_CONFLICT")
    if not diet_ok(user.diet, dish.is_veg, dish.contains_egg, dish.jain_friendly):
        reasons.append(f"not suitable for a {diet_label(user.diet)} diet")
        codes.append("DIET_CONFLICT")
    return DishVerdict(ok=not reasons, reasons=reasons, codes=codes)
