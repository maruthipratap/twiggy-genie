from datetime import timedelta

import pytest
from fastapi import HTTPException

from app import core
from app.api import group, GroupAction
from app.db import GroupInvite, SessionLocal, User, utcnow
from app.guardrails import ServiceError


def pair(budget=1000):
    with SessionLocal() as db:
        host = core.create_user(db, city="Hyderabad", budget=budget, address="Host address")
        guest = core.create_user(db, city="Hyderabad", budget=1000)
        core.add_to_cart(db, host, "d4")
        return host.id, guest.id


def request(uid, action, code="", **kwargs):
    with SessionLocal() as db:
        return group(GroupAction(action=action, code=code, **kwargs), db.get(User, uid), db)


def test_guest_suggests_host_approves_once():
    host, guest = pair()
    code = request(host, "create")["code"]
    view = request(guest, "view", code)
    assert set(view) == {"host", "restaurant", "menu"} and not view["host"]
    assert "Host address" not in str(view)
    with pytest.raises(ServiceError):
        request(guest, "suggest", code, dish_id="d1")
    request(guest, "suggest", code, dish_id="d4")
    choice = request(host, "view", code)["picks"][0]["choice"]
    with pytest.raises(HTTPException) as denied:
        request(guest, "accept", code, choice=choice)
    assert denied.value.status_code == 403
    with SessionLocal() as db:
        u = db.get(User, host)
        assert core.view_cart(db, u)["items"][0]["quantity"] == 1
        old = core.preview_order(db, u)["confirmation_id"]
    assert request(host, "accept", code, choice=choice)["items"][0]["quantity"] == 2
    with pytest.raises(ServiceError):
        request(host, "accept", code, choice=choice)
    with SessionLocal() as db:
        u = db.get(User, host)
        with pytest.raises(ServiceError):
            core.place_order(db, u, old)
        db.rollback()
        core.place_order(db, u, core.preview_order(db, u)["confirmation_id"])
    with pytest.raises(ServiceError):
        request(guest, "view", code)


def test_group_expiry_and_revalidation():
    host, guest = pair()
    code = request(host, "create")["code"]
    request(guest, "suggest", code, dish_id="d4")
    pick = request(host, "view", code)["picks"][0]
    with SessionLocal() as db:
        db.get(User, host).budget = pick["price"] + 1
        db.commit()
    with pytest.raises(ServiceError):
        request(host, "accept", code, choice=pick["choice"])
    assert request(host, "view", code)["picks"] == [pick]
    with SessionLocal() as db:
        db.get(User, guest).budget = 1
        db.commit()
    assert request(guest, "view", code)["menu"] == []
    with pytest.raises(ServiceError):
        request(host, "accept", code, choice=pick["choice"])
    with SessionLocal() as db:
        db.get(GroupInvite, host).expires = utcnow() - timedelta(seconds=1)
        db.commit()
    with pytest.raises(ServiceError):
        request(guest, "view", code)
