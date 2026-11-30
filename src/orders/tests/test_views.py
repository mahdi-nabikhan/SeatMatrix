import pytest
from django_tenants.utils import schema_context
from rest_framework import status

from promotions.models import Coupon

from .conftest import order_url


@pytest.mark.django_db(transaction=True)
def test_order_full_api_flow_live_map_guest_claim_and_checkout(setup_order_env):
    env = setup_order_env('test_ord_api', 'Order API Cinema', 'ord-api.lvh.me')
    client = env['client']
    tenant = env['tenant']
    showtime = env['showtime']
    ss1, ss2, ss3, _ = env['showtime_seats']

    live_url = order_url('showtime-live-seats', showtime_id=showtime.id)
    cart_url = order_url('order-cart')
    claim_url = order_url('order-cart-claim')
    checkout_url = order_url('order-checkout')
    list_url = order_url('order-list')

 
    res_hold = client.post(
        cart_url,
        {'showtime_id': showtime.id, 'showtime_seat_ids': [ss1.id, ss2.id]},
        format='json',
    )
    assert res_hold.status_code == status.HTTP_200_OK
    guest_token = res_hold.data['guest_token']
    assert res_hold['X-Guest-Token'] == guest_token
    assert res_hold.data['estimated_total'] == 200000


    res_map_me = client.get(live_url, HTTP_X_GUEST_TOKEN=guest_token)
    assert res_map_me.status_code == status.HTTP_200_OK
    statuses_me = {s['showtime_seat_id']: s['status'] for s in res_map_me.data['seats']}
    assert statuses_me[ss1.id] == 'RESERVED_BY_ME'
    assert statuses_me[ss3.id] == 'AVAILABLE'

    res_map_other = client.get(live_url)
    statuses_other = {s['showtime_seat_id']: s['status'] for s in res_map_other.data['seats']}
    assert statuses_other[ss1.id] == 'RESERVED'

  
    client.force_authenticate(user=env['user1'])
    assert client.post(claim_url).status_code == status.HTTP_400_BAD_REQUEST

    res_claim = client.post(claim_url, HTTP_X_GUEST_TOKEN=guest_token)
    assert res_claim.status_code == status.HTTP_200_OK
    assert res_claim.data['cart']['seat_ids'] == [ss1.id, ss2.id]


    res_get_cart = client.get(cart_url)
    assert res_get_cart.status_code == status.HTTP_200_OK
    assert res_get_cart.data['cart']['seat_ids'] == [ss1.id, ss2.id]

   
    client.force_authenticate(user=env['non_customer_user'])
    assert client.post(checkout_url, {}, format='json').status_code == status.HTTP_403_FORBIDDEN

    with schema_context(tenant.schema_name):
        Coupon.objects.create(code='SAVE20', discount_percentage=20, capacity=5)

    client.force_authenticate(user=env['user1'])
    res_checkout = client.post(checkout_url, {'coupon_code': 'SAVE20'}, format='json')
    assert res_checkout.status_code == status.HTTP_201_CREATED
    assert res_checkout.data['status'] == 'PENDING'
    assert res_checkout.data['total_amount'] == '200000'
    assert res_checkout.data['discount_amount'] == '40000'
    assert res_checkout.data['final_amount'] == '160000'
    assert len(res_checkout.data['tickets']) == 2
    order_number = res_checkout.data['order_number']


    res_map_after = client.get(live_url)
    statuses_after = {s['showtime_seat_id']: s['status'] for s in res_map_after.data['seats']}
    assert statuses_after[ss1.id] == 'RESERVED'
    assert statuses_after[ss2.id] == 'RESERVED'
    assert statuses_after[ss3.id] == 'AVAILABLE'


    res_list = client.get(list_url)
    assert res_list.status_code == status.HTTP_200_OK
    assert len(res_list.data) == 1

    detail_url = order_url('order-detail', order_number=order_number)
    assert client.get(detail_url).status_code == status.HTTP_200_OK


    client.force_authenticate(user=env['user2'])
    assert client.get(detail_url).status_code == status.HTTP_404_NOT_FOUND