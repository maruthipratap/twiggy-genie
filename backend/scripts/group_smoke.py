"""Exercise the invitation flow with two fresh competition profiles."""
import sys

import httpx


def main(base):
    with httpx.Client(base_url=base.rstrip('/') + '/api/', timeout=45) as c:
        def account():
            profile = dict(city='Bengaluru', diet='veg', allergens=['peanut'], budget=900)
            token = c.post('eval/token', json=profile).raise_for_status().json()['token']
            return {'Authorization': 'Bearer ' + token}

        host, guest = account(), account()
        item = dict(dish_id='D0001', quantity=1)
        c.post('cart/items', headers=host, json=item).raise_for_status()
        old = c.post('orders/preview', headers=host).raise_for_status().json()['confirmation_id']
        code = c.post('groups', headers=host, json={'action': 'create'}).raise_for_status().json()['code']

        def act(user, action, **kwargs):
            return c.post('groups', headers=user, json=dict(action=action, code=code, **kwargs))

        menu = act(guest, 'view').raise_for_status().json()['menu']
        assert any(x['dish_id'] == 'D0001' for x in menu)
        act(guest, 'suggest', dish_id='D0001').raise_for_status()
        choice = act(host, 'view').raise_for_status().json()['picks'][0]['choice']
        assert act(guest, 'accept', choice=choice).status_code == 403
        cart = act(host, 'accept', choice=choice).raise_for_status().json()
        assert cart['total'] == 686
        assert act(host, 'accept', choice=choice).status_code in (400, 404, 409)
        stale = c.post('orders', headers=host, json={'confirmation_id': old})
        assert stale.status_code in (400, 404, 409, 422)
        assert not c.get('orders', headers=host).raise_for_status().json()
        act(host, 'close').raise_for_status()
        assert act(guest, 'view').status_code == 404
        print('PASS group review, single acceptance, stale preview and invite closure')


if __name__ == '__main__':
    main(sys.argv[1])
