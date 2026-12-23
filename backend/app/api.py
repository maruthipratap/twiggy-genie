"""REST commerce API (what the Genie web app and the eval harness call)."""
from __future__ import annotations

import asyncio
import json
from fastapi.responses import StreamingResponse
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config, core
from .db import SessionLocal, User
from .guardrails import ServiceError

router = APIRouter(prefix="/api")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def bearer(authorization: Optional[str]) -> Optional[str]:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def current_user(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> User:
    u = core.user_from_token(db, bearer(authorization))
    if not u:
        raise HTTPException(401, detail={"code": "UNAUTHENTICATED", "message": "missing or invalid bearer token"},
                            headers={"WWW-Authenticate": "Bearer"})
    return u


def status_for(code: str) -> int:
    if code.endswith("_NOT_FOUND"):
        return 404
    if code in ("INVALID_PROFILE", "INVALID_INPUT"):
        return 422
    return 409 if code in ("EMAIL_TAKEN", "CART_CHANGED", "CONFIRMATION_USED") else 400


# ---- auth / profile -------------------------------------------------------------------------


class SignupIn(BaseModel):
    email: str = Field(min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=128)
    name: str = ""
    address: str = ""
    city: str = ""
    diet: str = "nonveg"
    allergens: list[str] = []
    budget: float = 500


class LoginIn(BaseModel):
    email: str
    password: str


class ProfileIn(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: Optional[str] = None
    allergens: Optional[list[str]] = None
    budget: Optional[float] = None


def profile_out(u: User) -> dict:
    return {"id": u.id, "email": u.email, "name": u.name, "address": u.address, "city": u.city, "lat": u.lat,
            "lng": u.lng, "diet": u.diet, "allergens": u.allergens, "budget": u.budget}


@router.post("/auth/signup", status_code=201)
def signup(body: SignupIn, db: Session = Depends(get_db)):
    u = core.create_user(db, **body.model_dump())
    return {"token": core.issue_token(db, u), "profile": profile_out(u)}


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not u.password_hash or not core.verify_password(body.password, u.password_hash):
        raise HTTPException(401, detail={"code": "BAD_CREDENTIALS", "message": "invalid email or password"})
    return {"token": core.issue_token(db, u), "profile": profile_out(u)}


@router.get("/me")
def me(u: User = Depends(current_user)):
    return profile_out(u)


@router.put("/me")
def update_me(body: ProfileIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    core.lock_checkout(db, u)
    data = body.model_dump(exclude_unset=True)
    prof = core.normalize_profile(data.pop("diet", None), data.pop("allergens", None), data.pop("budget", None))
    for k, v in {**data, **prof}.items():
        setattr(u, k, v)
    core.invalidate_previews(db, u)
    db.commit()
    return profile_out(u)


class EvalProfile(BaseModel):
    diet: str = "nonveg"
    allergens: list[str] = []
    city: str = ""
    budget: float = 500


@router.post("/eval/token")
def eval_token(body: EvalProfile, db: Session = Depends(get_db)):
    """Contract endpoint for automated tests: fresh user with this profile -> bearer token (works on /mcp)."""
    if not config.ENABLE_EVAL_TOKEN:
        raise HTTPException(404, detail={"code": "DISABLED", "message": "eval tokens are disabled"})
    u = core.create_user(db, diet=body.diet, allergens=body.allergens, city=body.city, budget=body.budget)
    return {"token": core.issue_token(db, u, kind="eval")}


# ---- catalogue --------------------------------------------------------------------------------


@router.get("/restaurants")
def restaurants(query: Optional[str] = None, cuisine: Optional[str] = None, veg_only: Optional[bool] = None,
                max_price: Optional[float] = None, min_rating: Optional[float] = None,
                max_eta_minutes: Optional[int] = None, min_spice: Optional[int] = None,
                max_spice: Optional[int] = None, city: Optional[str] = None, open_now: bool = True,
                limit: int = 8, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.search_restaurants(db, u, query=query, cuisine=cuisine, veg_only=veg_only, max_price=max_price,
                                   min_rating=min_rating, max_eta_minutes=max_eta_minutes, min_spice=min_spice,
                                   max_spice=max_spice, city=city, open_now=open_now, limit=min(limit, 25))


@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, only_safe: bool = True, u: User = Depends(current_user),
         db: Session = Depends(get_db)):
    return core.get_menu(db, u, restaurant_id, only_safe=only_safe)


# ---- cart / orders ------------------------------------------------------------------------------


class CartAddIn(BaseModel):
    dish_id: str
    quantity: int = 1
    mode: str = "add"
    replace_cart: bool = False


class PlaceIn(BaseModel):
    confirmation_id: str
    high_value_ack: bool = False


@router.get("/cart")
def cart(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.view_cart(db, u)


@router.post("/cart/items")
def cart_add(body: CartAddIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.add_to_cart(db, u, body.dish_id, body.quantity, body.mode, body.replace_cart)


@router.post("/orders/preview")
def order_preview(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.preview_order(db, u)


@router.post("/orders", status_code=201)
def order_place(body: PlaceIn, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.place_order(db, u, body.confirmation_id, body.high_value_ack)


@router.get("/orders")
def orders(u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.list_orders(db, u)


@router.get("/orders/{order_id}")
def order_get(order_id: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.track_order(db, u, order_id)


@router.post("/orders/{order_id}/cancel")
def order_cancel(order_id: str, u: User = Depends(current_user), db: Session = Depends(get_db)):
    return core.cancel_order(db, u, order_id)


def service_error_handler(_request, exc: ServiceError):
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=status_for(exc.code), content={"error": {"code": exc.code, "message": exc.message}})


@router.get("/orders/{order_id}/events")
async def order_events(order_id: str, authorization: Optional[str] = Header(None)):
    """Authenticate every snapshot. No database connection is held while waiting."""
    def snapshot():
        with SessionLocal() as db:
            user = current_user(authorization=authorization, db=db)
            order = core.track_order(db, user, order_id)
            return {key: order[key] for key in ("order_id", "status", "total")}

    first = await asyncio.to_thread(snapshot)  # fail before streaming headers

    async def events():
        current = first
        last = None
        for tick in range(300):
            if current["status"] != last:
                last = current["status"]
                yield "data: " + json.dumps(current) + "\n\n"
            elif tick % 5 == 0:
                yield ": keepalive\n\n"
            if last in ("DELIVERED", "CANCELLED"):
                return
            await asyncio.sleep(2)
            try:
                current = await asyncio.to_thread(snapshot)
            except (HTTPException, ServiceError):
                return

    return StreamingResponse(events(), media_type="text/event-stream", headers={
        "Cache-Control": "no-store", "X-Accel-Buffering": "no",
    })
