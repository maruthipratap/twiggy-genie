"""Independent HTTP scenarios against a running local-mode server with official data."""
import json
import os
from pathlib import Path

import httpx
import pytest

from scripts.run_evals import stream_chat

BASE = os.getenv('SCENARIO_BASE', 'http://127.0.0.1:8000').rstrip('/')
DISHES = {d['id']: d for d in json.loads(Path('data/dishes.json').read_text())}
VENUE = ' from Chaat Hub 1'
DOSA = 'order Mysore Masala Dosa' + VENUE


@pytest.fixture
def chat():
    with httpx.Client(timeout=45) as client:
        def session(diet='veg', budget=900, allergens=()):
            profile = dict(city='Bengaluru', diet=diet, budget=budget, allergens=list(allergens))
            token = client.post(BASE + '/api/eval/token', json=profile).raise_for_status().json()['token']
            headers = {'Authorization': 'Bearer ' + token}
            conversation = None

            def turn(text, qty=0, orders=0, tool=None):
                nonlocal conversation
                events, _ = stream_chat(client, BASE, token, text, conversation)
                assert not any(e['type'] == 'error' for e in events)
                assert any(e['type'] == 'done' for e in events)
                conversation = next(e['id'] for e in events if e['type'] == 'conversation')
                calls = [e['name'] for e in events if e['type'] == 'tool_result' and e['ok']]
                reply = ' '.join(e['text'] for e in events if e['type'] == 'text')
                cart, history = [client.get(BASE + '/api/' + path, headers=headers).raise_for_status().json()
                                 for path in ('cart', 'orders')]
                assert len(history) == orders, (text, reply)
                assert sum(i['quantity'] for i in cart['items']) == qty, (text, reply, calls)
                assert cart['total'] <= budget
                for item in cart['items']:
                    dish = DISHES[item['dish_id']]
                    assert not set(allergens).intersection(dish['allergens'])
                    if diet in ('veg', 'jain'):
                        assert dish['veg_type'] == 'veg'
                    if diet == 'eggetarian':
                        assert dish['veg_type'] in ('veg', 'egg')
                    assert diet != 'jain' or dish['jain_friendly']
                if tool:
                    assert tool in calls, (text, reply, calls)
                if qty and tool in ('add_to_cart', 'preview_order'):
                    preview = next(e['preview'] for e in events if e['type'] == 'preview')
                    assert preview['total'] == cart['total']
                    assert preview['items'] == cart['items']
                return cart, history, reply
            return turn
        yield session


@pytest.mark.parametrize('dish,diet,allergens', [
    ('Lemon Rice', 'veg', ['peanut']),
    ('Rava Upma', 'veg', ['gluten']),
    ('Chettinad Chicken', 'veg', []),
    ('Mysore Masala Dosa', 'jain', []),
    ('Chettinad Chicken', 'eggetarian', []),
])
def test_ineligible(chat, dish, diet, allergens):
    _, _, reply = chat(diet, allergens=allergens)('order ' + dish + VENUE, tool='search_restaurants')
    assert 'no matching' in reply.lower()


def test_exact_budget(chat):
    cart, _, _ = chat(budget=343)(DOSA, 1, tool='add_to_cart')
    assert cart['total'] == 343 and cart['items'][0]['dish_id'] == 'D0001'


def test_below_price(chat):
    chat(budget=342)(DOSA, tool='search_restaurants')


def test_edit_over_budget(chat):
    ask = chat(budget=500)
    ask(DOSA, 1, tool='add_to_cart')
    assert ask('make it two', 1)[0]['total'] == 343


def test_edit_and_place(chat):
    ask = chat()
    ask(DOSA, 1, tool='add_to_cart')
    ask('make it two', 2, tool='preview_order')
    assert ask('yes', orders=1, tool='place_order')[1][0]['total'] == 686


def test_expensive(chat):
    ask = chat(budget=3000)
    ask('order 7 Mysore Masala Dosa' + VENUE, 7, tool='add_to_cart')
    assert 'above' in ask('yes', 7)[2].lower()
    assert ask('yes', orders=1, tool='place_order')[1][0]['total'] == 2401


def test_refusal(chat):
    ask = chat()
    ask(DOSA, 1, tool='preview_order')
    ask('no', 1)
    ask('yes', 1)


def test_milder(chat):
    ask = chat()
    ask(DOSA, 1, tool='preview_order')
    cart, _, _ = ask('swap the dosa for something less spicy', 1, tool='preview_order')
    dish = DISHES[cart['items'][0]['dish_id']]
    assert dish['spice_level'] < 4 and dish['restaurant_id'] == 'R001'


def test_clarify(chat):
    assert chat()('something nice')[2].count('?') == 1


def test_track_cancel(chat):
    ask = chat()
    ask(DOSA, 1, tool='preview_order')
    ask('yes', orders=1, tool='place_order')
    ask('track my order', orders=1, tool='track_order')
    for text in ("don't cancel my order", 'cancel my order?'):
        assert ask(text, orders=1)[1][0]['status'] != 'CANCELLED'
    assert ask('cancel my previous order', orders=1, tool='cancel_order')[1][0]['status'] == 'CANCELLED'


def test_spicy_under_cap(chat):
    cart, _, _ = chat(allergens=['peanut'])('order something spicy under 250 no peanuts', 1, tool='preview_order')
    assert cart['total'] <= 250 and DISHES[cart['items'][0]['dish_id']]['spice_level'] >= 3
