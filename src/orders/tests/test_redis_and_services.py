from unittest.mock import patch

import pytest
from django_tenants.utils import schema_context
from rest_framework.exceptions import ValidationError

from operations.models import ShowtimeSeat
from orders.models import Order, Ticket
from orders.redis_locks import (
    claim_guest_cart,
    get_cart,
    get_locked_seats_map,
    hold_seats_in_redis,
    release_cart,
)
from orders.services import checkout_cart_to_order, hold_showtime_seats
from promotions.models import Coupon


@pytest.mark.django_db(transaction=True)
def test_redis_locks_and_checkout_services(setup_order_env):
    env = setup_order_env("test_ord_svc", "Order Svc Cinema", "ord-svc.lvh.me")
    tenant = env["tenant"]
    showtime = env["showtime"]
    ss1, ss2, ss3, ss4 = env["showtime_seats"]

    with schema_context(tenant.schema_name):

        assert (
            hold_seats_in_redis(
                owner_id="guest:tok1",
                showtime_id=showtime.id,
                seat_ids=[ss1.id, ss2.id],
            )
            is True
        )
        assert (
            hold_seats_in_redis(
                owner_id="guest:tok2",
                showtime_id=showtime.id,
                seat_ids=[ss2.id, ss3.id],
            )
            is False
        )

        assert (
            hold_seats_in_redis(owner_id="guest:tok1", showtime_id=showtime.id, seat_ids=[ss1.id])
            is True
        )
        locked = get_locked_seats_map(showtime_id=showtime.id, seat_ids=[ss1.id, ss2.id])
        assert locked == {ss1.id: "guest:tok1"}

        claimed = claim_guest_cart(guest_token="tok1", user_id=env["user1"].id)
        assert claimed == {"showtime_id": showtime.id, "seat_ids": [ss1.id]}
        assert get_cart("guest:tok1") is None
        assert get_cart(f'user:{env["user1"].id}') == claimed
        order = checkout_cart_to_order(customer=env["customer1"])
        assert order.status == "PENDING"
        assert order.total_amount == 100000
        assert order.final_amount == 100000
        assert Ticket.objects.filter(order=order, showtime_seat=ss1).exists()
        ss1.refresh_from_db()
        assert ss1.status == "RESERVED"
        assert get_cart(f'user:{env["user1"].id}') is None

        with pytest.raises(ValidationError):
            hold_showtime_seats(
                owner_id=f'user:{env["user2"].id}',
                showtime_id=showtime.id,
                showtime_seat_ids=[ss1.id],
            )

        Coupon.objects.create(code="FREE100", discount_percentage=100, capacity=5)
        hold_showtime_seats(
            owner_id=f'user:{env["user2"].id}',
            showtime_id=showtime.id,
            showtime_seat_ids=[ss3.id, ss4.id],
        )

        with patch("orders.services.send_order_confirmation_task.delay") as mock_mail:
            free_order = checkout_cart_to_order(customer=env["customer2"], coupon_code="FREE100")

        assert free_order.status == "PAID"
        assert free_order.total_amount == 200000
        assert free_order.discount_amount == 200000
        assert free_order.final_amount == 0
        assert ShowtimeSeat.objects.filter(id__in=[ss3.id, ss4.id], status="SOLD").count() == 2
        mock_mail.assert_called_once_with(tenant.schema_name, free_order.id)

        release_cart(f'user:{env["user2"].id}')
