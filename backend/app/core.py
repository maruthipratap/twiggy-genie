"""Twiggy domain logic. REST routes and MCP tools are thin wrappers over these functions, so every
rule (guardrails, confirmation, lifecycle) lives in exactly one place."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import secrets
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from . import config
from .db import GroupInvite, ApiToken, Cart, CartItem, Confirmation, Dish, Order, Restaurant, User, utcnow
from .guardrails import ServiceError, check_dish, sanitize_untrusted

IST = ZoneInfo("Asia/Kolkata")
LIFECYCLE = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
MAX_LINE_QTY = 20
VALID_DIETS = {"veg", "nonveg", "jain", "eggetarian"}


# ---------------------------------------------------------------------------------------------
# auth
# ---------------------------------------------------------------------------------------------


def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${h.hex()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
        calc = hashlib.scrypt(pw.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
        return secrets.compare_digest(calc.hex(), h)
    except Exception:
        return False


def _hash_token(t: str) -> str:
    return hashlib.sha256(t.encode()).hexdigest()


def issue_token(db: Session, user: User, kind: str = "session") -> str:
    tok = "tw_" + secrets.token_urlsafe(32)
    db.add(ApiToken(token_hash=_hash_token(tok), user_id=user.id, kind=kind))
    db.commit()
    return tok


def user_from_token(db: Session, token: Optional[str]) -> Optional[User]:
    if not token:
        return None
    row = db.scalar(select(ApiToken).where(ApiToken.token_hash == _hash_token(token)))
    return db.get(User, row.user_id) if row else None


def normalize_profile(diet: Optional[str], allergens: Optional[list], budget: Optional[float]):
    out = {}
    if diet is not None:
        d = diet.strip().lower().replace("-", "").replace("_", "").replace(" ", "")
        d = {"vegetarian": "veg", "nonvegetarian": "nonveg", "nonveg": "nonveg"}.get(d, d)
        if d not in VALID_DIETS:
            raise ServiceError("INVALID_PROFILE", f"diet must be one of {sorted(VALID_DIETS)}")
        out["diet"] = d
    if allergens is not None:
        out["allergens"] = sorted({a.strip().lower() for a in allergens if a and a.strip()})
    if budget is not None:
        if not math.isfinite(budget) or budget <= 0:
            raise ServiceError("INVALID_PROFILE", "budget must be positive")
        out["budget"] = float(budget)
    return out


def create_user(db: Session, *, email=None, password=None, name="", address="", city="", lat=None, lng=None,
                diet="nonveg", allergens=None, budget=500.0) -> User:
    if email:
        if db.scalar(select(User).where(User.email == email.lower())):
            raise ServiceError("EMAIL_TAKEN", "an account with this email already exists")
    prof = normalize_profile(diet, allergens or [], budget)
    u = User(email=email.lower() if email else None, password_hash=hash_password(password) if password else None,
             name=name, address=address, city=city, lat=lat, lng=lng, **prof)
    db.add(u)
    db.commit()
    return u


# ---------------------------------------------------------------------------------------------
# geo / ETA / opening hours
# ---------------------------------------------------------------------------------------------


def haversine_km(lat1, lng1, lat2, lng2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _city_centroid(db: Session, city: str) -> Optional[tuple[float, float]]:
    rows = db.execute(select(Restaurant.lat, Restaurant.lng).where(Restaurant.city.ilike(city))).all()
    return (sum(r[0] for r in rows) / len(rows), sum(r[1] for r in rows) / len(rows)) if rows else None


def user_location(db: Session, user: User) -> Optional[tuple[float, float]]:
    if user.lat is not None and user.lng is not None:
        return user.lat, user.lng
    return _city_centroid(db, user.city) if user.city else None


def travel_minutes(loc: Optional[tuple[float, float]], r: Restaurant) -> int:
    if loc is None:
        return 15  # unknown address: assume a typical hop rather than refusing
    km = haversine_km(loc[0], loc[1], r.lat, r.lng)
    return int(round(km / config.COURIER_SPEED_KMPH * 60 + config.HANDOFF_MINUTES))


def is_open_now(r: Restaurant, now: Optional[dt.datetime] = None) -> bool:
    if not r.is_open:
        return False
    if r.open_time and r.close_time:
        t = (now or dt.datetime.now(IST)).astimezone(IST).strftime("%H:%M")
        o, c = r.open_time, r.close_time
        return (o <= t < c) if o <= c else (t >= o or t < c)  # overnight windows
    return True


# ---------------------------------------------------------------------------------------------
# serialisation
# ---------------------------------------------------------------------------------------------


def _dish_dict(d: Dish, user: User, travel: int, verdict=None) -> dict:
    v = verdict or check_dish(user, d)
    return {
        "dish_id": d.id, "name": d.name, "price": d.price, "is_veg": d.is_veg,
        "jain_friendly": d.jain_friendly, "spice_level": d.spice_level, "allergens": d.allergens or [],
        "prep_minutes": d.prep_minutes, "eta_minutes": d.prep_minutes + travel, "rating": d.rating,
        "safe_for_you": v.ok, "warnings": v.reasons,
    }


def _restaurant_dict(r: Restaurant, travel: int) -> dict:
    desc, flagged = sanitize_untrusted(r.description or "")
    return {
        "restaurant_id": r.id, "name": r.name, "cuisines": [c for c in r.cuisine.split(",") if c],
        "city": r.city, "rating": r.rating, "is_open": is_open_now(r), "open_hours": r.open_hours,
        "travel_minutes": travel,
        "description": desc, "description_sanitized": flagged,
    }


# ---------------------------------------------------------------------------------------------
# search / menu
# ---------------------------------------------------------------------------------------------


def search_restaurants(db: Session, user: User, *, query=None, restaurant_name=None, cuisine=None, veg_only=None, max_price=None,
                       min_rating=None, max_eta_minutes=None, min_spice=None, max_spice=None, city=None,
                       open_now=True, limit=8, favorites_only=False) -> dict:
    """Restaurants with their best matching dishes. The user's diet/allergens are ALWAYS applied: an
    unsafe dish is never returned, so the agent cannot even propose it."""
    city = city or user.city
    favorites = {}
    if favorites_only:
        # One vote per delivered order, independent of serving count.
        for order in list_orders(db, user):
            if order["status"] == "DELIVERED":
                for dish_id in {item["dish_id"] for item in order["items"]}:
                    favorites[dish_id] = favorites.get(dish_id, 0) + 1
        open_now = True
        city = user.city
    q = select(Restaurant)
    if city:
        q = q.where(Restaurant.city.ilike(city))
    if cuisine:
        q = q.where(Restaurant.cuisine.ilike(f"%{cuisine.lower()}%"))
    if min_rating is not None:
        q = q.where(Restaurant.rating >= min_rating)
    restaurants = db.scalars(q).all()
    loc = user_location(db, user)
    ql = (query or "").lower().strip()

    results, hidden_unsafe = [], 0
    for r in restaurants:
        if restaurant_name is not None and r.name.casefold() != restaurant_name.strip().casefold():
            continue
        if open_now and not is_open_now(r):
            continue
        travel = travel_minutes(loc, r)
        matches = []
        for d in r.dishes:
            if favorites_only and d.id not in favorites:
                continue
            if not d.available:
                continue
            if veg_only and not d.is_veg:
                continue
            if d.price > user.budget or (max_price is not None and d.price > max_price):
                continue
            if min_spice is not None and d.spice_level < min_spice:
                continue
            if max_spice is not None and d.spice_level > max_spice:
                continue
            if max_eta_minutes is not None and d.prep_minutes + travel > max_eta_minutes:
                continue
            # A named venue must not turn a missing dish into an unrelated menu hit.
            if restaurant_name is not None and ql and ql not in d.name.lower():
                continue
            if ql and ql not in d.name.lower() and ql not in (d.description or "").lower() and ql not in r.name.lower() \
                    and ql not in r.cuisine.lower():
                continue
            v = check_dish(user, d)
            if not v.ok:
                hidden_unsafe += 1
                continue
            matches.append(_dish_dict(d, user, travel, v))
        if not matches:
            continue
        matches.sort(key=lambda m: (-m["rating"], m["eta_minutes"]))
        if favorites_only:
            matches.sort(key=lambda d: -favorites[d["dish_id"]])
        row = _restaurant_dict(r, travel)
        row["best_eta_minutes"] = min(m["eta_minutes"] for m in matches)
        row["matching_dishes"] = matches[:5]
        results.append(row)

    results.sort(key=lambda x: (-x["rating"], x["best_eta_minutes"]))
    if favorites_only:
        results.sort(key=lambda r: -favorites[r["matching_dishes"][0]["dish_id"]])
    return {"restaurants": results[:limit], "total_matches": len(results),
            "hidden_unsafe_dishes": hidden_unsafe,
            "applied_profile": {"diet": user.diet, "allergens": user.allergens, "city": city}}


def get_menu(db: Session, user: User, restaurant_id: str, *, only_safe=True) -> dict:
    r = db.get(Restaurant, restaurant_id)
    if not r:
        raise ServiceError("RESTAURANT_NOT_FOUND", f"no restaurant with id {restaurant_id}")
    travel = travel_minutes(user_location(db, user), r)
    dishes, hidden = [], 0
    for d in sorted(r.dishes, key=lambda x: x.name):
        if not d.available:
            continue
        v = check_dish(user, d)
        if only_safe and (not v.ok or d.price > user.budget):
            hidden += 1
            continue
        dishes.append(_dish_dict(d, user, travel, v))
    out = _restaurant_dict(r, travel)
    out.update({"dishes": dishes, "hidden_unsafe_dishes": hidden})
    return out


# ---------------------------------------------------------------------------------------------
# cart
# ---------------------------------------------------------------------------------------------


def lock_checkout(db: Session, user: User) -> None:
    # Serialize edits and checkout for one account, including two distinct previews.
    if db.get_bind().dialect.name == "sqlite":
        db.execute(update(User).where(User.id == user.id).values(budget=User.budget))
    db.refresh(user, with_for_update=True)


def enforce_budget(total: float, budget: float) -> None:
    if not math.isfinite(total) or round(total, 2) > budget:
        raise ServiceError("BUDGET_EXCEEDED", f"Cart Rs {total:g} exceeds your Rs {budget:g} limit.")


def _get_cart(db: Session, user: User, *, create=True) -> Cart:
    cart = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if not cart:
        cart = Cart(user_id=user.id)
        if create:
            db.add(cart)
            db.flush()
    return cart


def add_to_cart(db: Session, user: User, dish_id: str, quantity: int = 1, mode: str = "add",
                replace_cart: bool = False, max_total: Optional[float] = None,
                replace_dish_id: Optional[str] = None) -> dict:
    """mode='add' adds `quantity` more; mode='set' sets the line to `quantity` (0 removes it)."""
    if mode not in ("add", "set"):
        raise ServiceError("INVALID_INPUT", "mode must be 'add' or 'set'")
    if quantity < 0 or quantity > MAX_LINE_QTY:
        raise ServiceError("INVALID_INPUT", f"quantity must be between 0 and {MAX_LINE_QTY}")
    lock_checkout(db, user)
    dish = db.get(Dish, dish_id)
    if not dish or (not dish.available and not (mode == "set" and quantity == 0)):
        raise ServiceError("DISH_NOT_FOUND", f"dish {dish_id} is not available")
    cart = _get_cart(db, user)
    existing = next((i for i in cart.items if i.dish_id == dish_id), None)
    removing = mode == "set" and quantity == 0

    old = None
    if replace_dish_id is not None:
        old = next((i for i in cart.items if i.dish_id == replace_dish_id), None)
        if (not old or existing or removing or replace_cart or cart.restaurant_id != dish.restaurant_id
                or quantity != old.quantity):
            raise ServiceError("CART_CHANGED", "Review the original line and its quantity before swapping.")
    if not removing:  # removing something is always allowed; adding is where the rules bite
        rest = db.get(Restaurant, dish.restaurant_id)
        if not is_open_now(rest):
            raise ServiceError("RESTAURANT_CLOSED", f"{rest.name} is closed right now")
        v = check_dish(user, dish)
        if not v.ok:
            raise ServiceError(v.codes[0], f"'{dish.name}' {'; '.join(v.reasons)}. It was NOT added.")
        if not quantity:
            raise ServiceError("INVALID_INPUT", "quantity must be positive to add a dish")
        switching = cart.restaurant_id and cart.restaurant_id != dish.restaurant_id and cart.items
        if switching:
            if not replace_cart:
                raise ServiceError("MULTI_RESTAURANT", "your cart has items from another restaurant. Ask the user "
                                   "whether to start a new cart, then retry with replace_cart=true.")
        new_qty = quantity + (existing.quantity if existing and mode == "add" else 0)
        if new_qty > MAX_LINE_QTY:
            raise ServiceError("INVALID_INPUT", "line quantity exceeds the limit")
        other_total = 0 if switching else sum(
            db.get(Dish, i.dish_id).price * i.quantity for i in cart.items if i is not existing and i is not old)
        cap = min(user.budget, max_total) if max_total is not None else user.budget
        enforce_budget(other_total + new_qty * dish.price, cap)
        if old is not None:
            cart.items.remove(old)
        if switching:
            cart.items.clear()
            existing = None
        cart.restaurant_id = dish.restaurant_id

    if removing:
        if existing:
            cart.items.remove(existing)
    elif existing:
        existing.quantity = new_qty
    else:
        if quantity == 0:
            raise ServiceError("INVALID_INPUT", "quantity must be at least 1 to add a dish")
        cart.items.append(CartItem(dish_id=dish_id, quantity=quantity))
    if not cart.items:
        cart.restaurant_id = None
    # A later edit that restores identical quantities must still require a new preview.
    invalidate_previews(db, user)
    db.commit()
    return view_cart(db, user)


def view_cart(db: Session, user: User) -> dict:
    cart = _get_cart(db, user, create=False)
    lines, subtotal, warnings, prep, rest = [], 0.0, [], 0, None
    for it in cart.items:
        d = db.get(Dish, it.dish_id)
        rest = rest or db.get(Restaurant, d.restaurant_id)
        v = check_dish(user, d)  # re-check: the profile may have changed since adding
        if not v.ok:
            warnings.append(f"'{d.name}' {'; '.join(v.reasons)} - remove it before ordering")
        lines.append({"dish_id": d.id, "name": d.name, "unit_price": d.price, "quantity": it.quantity,
                      "line_total": round(d.price * it.quantity, 2), "spice_level": d.spice_level})
        subtotal += d.price * it.quantity
        prep = max(prep, d.prep_minutes)
    if rest is not None and not is_open_now(rest):
        warnings.append(f"{rest.name} is closed right now")
    total = round(subtotal, 2)
    eta = prep + travel_minutes(user_location(db, user), rest) if rest else None
    return {
        "restaurant_id": rest.id if rest else None, "restaurant_name": rest.name if rest else None,
        "items": lines, "total": total, "eta_minutes": eta, "is_empty": not lines,
        "within_budget": total <= user.budget, "budget": user.budget,
        "needs_high_value_ack": total > config.HIGH_VALUE_THRESHOLD, "warnings": warnings,
    }


# ---------------------------------------------------------------------------------------------
# preview -> place (confirmation id lives in code)
# ---------------------------------------------------------------------------------------------


def invalidate_previews(db: Session, user: User) -> None:
    db.execute(update(Confirmation).where(Confirmation.user_id == user.id,
                                          Confirmation.used_at.is_(None)).values(cart_hash="changed"))


def _cart_hash(cart_view: dict) -> str:
    canon = json.dumps([cart_view["restaurant_id"],
                        sorted((i["dish_id"], i["quantity"], i["unit_price"]) for i in cart_view["items"])])
    return hashlib.sha256(canon.encode()).hexdigest()


def _validate_cart_for_order(db: Session, user: User, cv: dict) -> None:
    """Final gate, run at BOTH preview and place time (state can change in between)."""
    if cv["is_empty"]:
        raise ServiceError("CART_EMPTY", "the cart is empty")
    enforce_budget(cv["total"], user.budget)
    rest = db.get(Restaurant, cv["restaurant_id"])
    if not is_open_now(rest):
        raise ServiceError("RESTAURANT_CLOSED", f"{rest.name} is closed right now")
    for line in cv["items"]:
        d = db.get(Dish, line["dish_id"])
        if not d.available:
            raise ServiceError("DISH_NOT_FOUND", "Remove unavailable items before checkout.")
        v = check_dish(user, d)
        if not v.ok:
            raise ServiceError(v.codes[0], f"'{d.name}' {'; '.join(v.reasons)}. Remove it from the cart.")


def preview_order(db: Session, user: User) -> dict:
    lock_checkout(db, user)
    cv = view_cart(db, user)
    _validate_cart_for_order(db, user, cv)
    cid = "cnf_" + secrets.token_hex(8)
    exp = utcnow() + dt.timedelta(seconds=config.CONFIRMATION_TTL_SECONDS)
    db.add(Confirmation(id=cid, user_id=user.id, cart_hash=_cart_hash(cv), total=cv["total"],
                        needs_high_value_ack=cv["needs_high_value_ack"], expires_at=exp))
    db.commit()
    return {**cv, "confirmation_id": cid, "expires_at": exp.isoformat(),
            "over_budget": cv["total"] > user.budget,
            "instructions": "Show this preview to the user and only call place_order after they explicitly say yes."
            + (f" Total exceeds Rs {config.HIGH_VALUE_THRESHOLD:g}: ask the user to reconfirm the amount, then pass "
               "high_value_ack=true." if cv["needs_high_value_ack"] else "")}


def _aware(t: dt.datetime) -> dt.datetime:
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def place_order(db: Session, user: User, confirmation_id: str, high_value_ack: bool = False) -> dict:
    lock_checkout(db, user)
    conf = db.get(Confirmation, confirmation_id or "")
    # Same error for "unknown" and "someone else's" so ids cannot be probed across users.
    if not conf or conf.user_id != user.id:
        raise ServiceError("INVALID_CONFIRMATION", "unknown confirmation id. Call preview_order first.")
    if conf.used_at is not None:
        raise ServiceError("CONFIRMATION_USED", "this confirmation was already used. Call preview_order again.")
    if _aware(conf.expires_at) <= utcnow():
        raise ServiceError("CONFIRMATION_EXPIRED", "this confirmation expired. Call preview_order again.")

    cv = view_cart(db, user)
    if _cart_hash(cv) != conf.cart_hash:
        raise ServiceError("CART_CHANGED", "the cart changed after the preview. Call preview_order again and "
                           "show the user the new cart.")
    _validate_cart_for_order(db, user, cv)
    if conf.needs_high_value_ack and not high_value_ack:
        raise ServiceError("HIGH_VALUE_NOT_ACKNOWLEDGED", f"total Rs {conf.total:g} is above Rs "
                           f"{config.HIGH_VALUE_THRESHOLD:g}. Ask the user to reconfirm the amount, then retry "
                           "with high_value_ack=true.")

    # Single-use, atomically: only one concurrent caller can flip used_at from NULL.
    res = db.execute(update(Confirmation).where(Confirmation.id == conf.id, Confirmation.used_at.is_(None))
                     .values(used_at=utcnow()))
    if res.rowcount != 1:
        db.rollback()
        raise ServiceError("CONFIRMATION_USED", "this confirmation was already used.")

    order = Order(id="TW-" + secrets.token_hex(4).upper(), user_id=user.id, restaurant_id=cv["restaurant_id"],
                  restaurant_name=cv["restaurant_name"], status="PLACED", total=cv["total"],
                  eta_minutes=cv["eta_minutes"] or 0,
                  items=[{"dish_id": i["dish_id"], "name": i["name"], "price": i["unit_price"],
                          "quantity": i["quantity"]} for i in cv["items"]])
    db.add(order)
    invalidate_previews(db, user)
    cart = _get_cart(db, user)
    cart.items.clear()
    cart.restaurant_id = None
    invite = db.get(GroupInvite, user.id)
    if invite:
        db.delete(invite)
    db.commit()
    return _order_dict(order)


# ---------------------------------------------------------------------------------------------
# orders + simulator
# ---------------------------------------------------------------------------------------------


def _advance(order: Order, now: Optional[dt.datetime] = None) -> None:
    """Lazy simulator: status is a pure function of time since placement, so there is no background
    worker to keep alive on free hosting, and it is deterministic to test."""
    if order.status in ("CANCELLED", "DELIVERED"):
        return
    elapsed = ((now or utcnow()) - _aware(order.placed_at)).total_seconds()
    idx, acc = 0, 0
    for step in config.ORDER_STEP_SECONDS:
        acc += step
        if elapsed >= acc:
            idx += 1
    order.status = LIFECYCLE[min(idx, len(LIFECYCLE) - 1)]


def _order_dict(o: Order) -> dict:
    placed = _aware(o.placed_at)
    remaining = max(0, o.eta_minutes - int((utcnow() - placed).total_seconds() // 60))
    return {"order_id": o.id, "status": o.status, "restaurant_name": o.restaurant_name, "items": o.items,
            "total": o.total, "placed_at": placed.isoformat(),
            "eta_minutes_remaining": 0 if o.status in ("DELIVERED", "CANCELLED") else remaining,
            "can_cancel": o.status in ("PLACED", "ACCEPTED")}


def _find_order(db: Session, user: User, order_id: Optional[str]) -> Order:
    if order_id:
        o = db.get(Order, order_id)
        if not o or o.user_id != user.id:
            raise ServiceError("ORDER_NOT_FOUND", f"no order {order_id}")
        return o
    o = db.scalar(select(Order).where(Order.user_id == user.id).order_by(Order.placed_at.desc()))
    if not o:
        raise ServiceError("ORDER_NOT_FOUND", "you have no orders yet")
    return o


def track_order(db: Session, user: User, order_id: Optional[str] = None) -> dict:
    o = _find_order(db, user, order_id)
    _advance(o)
    db.commit()
    return _order_dict(o)


def cancel_order(db: Session, user: User, order_id: str) -> dict:
    o = _find_order(db, user, order_id)
    _advance(o)
    if o.status == "CANCELLED":
        raise ServiceError("ALREADY_CANCELLED", "this order is already cancelled")
    if o.status not in ("PLACED", "ACCEPTED"):
        db.commit()
        raise ServiceError("CANNOT_CANCEL", f"order is {o.status}; it can only be cancelled before preparation starts")
    o.status = "CANCELLED"
    o.cancelled_at = utcnow()
    db.commit()
    return _order_dict(o)


def list_orders(db: Session, user: User) -> list[dict]:
    rows = db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.placed_at.desc())).all()
    for o in rows:
        _advance(o)
    db.commit()
    return [_order_dict(o) for o in rows]
