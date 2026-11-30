import pytest
from django.db import IntegrityError, transaction
from django_tenants.utils import schema_context

from orders.models import Order, Ticket


@pytest.mark.django_db(transaction=True)
def test_order_and_ticket_models(setup_order_env):
    env = setup_order_env("test_ord_mdl", "Order Model Cinema", "ord-mdl.lvh.me")
    tenant = env["tenant"]
    customer = env["customer1"]
    ss1 = env["showtime_seats"][0]

    with schema_context(tenant.schema_name):
        order = Order.objects.create(
            customer=customer,
            order_number="ORD-2601010000ABCDEF",
            total_amount=100000,
            discount_amount=0,
            final_amount=100000,
        )
        assert order.status == "PENDING"
        assert "ORD-2601010000ABCDEF" in str(order)
        assert customer.user.username in str(order)

        # یکتا بودن order_number
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Order.objects.create(customer=customer, order_number="ORD-2601010000ABCDEF")

        ticket = Ticket.objects.create(order=order, showtime_seat=ss1, price=100000)
        assert ticket.ticket_code is not None
        assert str(ticket.ticket_code) in str(ticket)

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Ticket.objects.create(order=order, showtime_seat=ss1, price=100000)
