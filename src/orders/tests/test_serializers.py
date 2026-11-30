import pytest
from django_tenants.utils import schema_context

from orders.api.v1.serializers import (
    CheckoutInputSerializer,
    HoldSeatsInputSerializer,
    OrderSerializer,
)
from orders.models import Order, Ticket


@pytest.mark.django_db(transaction=True)
def test_order_serializers(setup_order_env):
    env = setup_order_env('test_ord_ser', 'Order Ser Cinema', 'ord-ser.lvh.me')
    tenant = env['tenant']

    # 1. HoldSeatsInputSerializer: حذف تکراری و مرتب‌سازی + محدودیت max_length=10
    ser = HoldSeatsInputSerializer(data={'showtime_id': 1, 'showtime_seat_ids': [5, 2, 5, 3]})
    assert ser.is_valid(), ser.errors
    assert ser.validated_data['showtime_seat_ids'] == [2, 3, 5]

    assert not HoldSeatsInputSerializer(data={'showtime_id': 1, 'showtime_seat_ids': []}).is_valid()
    assert not HoldSeatsInputSerializer(
        data={'showtime_id': 1, 'showtime_seat_ids': list(range(1, 12))}
    ).is_valid()


    assert CheckoutInputSerializer(data={}).is_valid()
    assert CheckoutInputSerializer(data={'coupon_code': 'YALDA'}).is_valid()
    assert CheckoutInputSerializer(data={'coupon_code': ''}).is_valid()


    with schema_context(tenant.schema_name):
        order = Order.objects.create(
            customer=env['customer1'],
            order_number='ORD-2601010000AAAAAA',
            status='PAID',
            total_amount=100000,
            discount_amount=20000,
            final_amount=80000,
        )
        Ticket.objects.create(order=order, showtime_seat=env['showtime_seats'][0], price=100000)

        data = OrderSerializer(order).data
        assert data['order_number'] == 'ORD-2601010000AAAAAA'
        assert data['status_display'] == 'Paid Successfully'
        assert len(data['tickets']) == 1
        assert data['tickets'][0]['row_label'] == 'A'
        assert data['tickets'][0]['seat_number'] == 1
        assert data['tickets'][0]['is_vip'] is True