from unittest.mock import MagicMock, patch

import pytest
from django_tenants.utils import schema_context
from rest_framework.exceptions import ValidationError

from operations.models import ShowtimeSeat
from orders.models import Order, Ticket
from payments.gateways import GatewayError
from payments.models import Transaction
from payments.services import initiate_payment, verify_payment


@pytest.mark.django_db(transaction=True)
def test_initiate_and_verify_payment_services(setup_payment_env):
    env = setup_payment_env("test_pay_svc", "Pay Svc Cinema", "pay-svc.lvh.me")
    tenant = env["tenant"]

    paid_order, _ = env["create_pending_order"](
        "ORD-SVC-PAID", [0], final_amount=100000, status="PAID"
    )
    free_order, _ = env["create_pending_order"](
        "ORD-SVC-FREE", [1], final_amount=0, status="PENDING"
    )
    with schema_context(tenant.schema_name):
        with pytest.raises(ValidationError):
            initiate_payment(order=paid_order, callback_url="http://cb")
        with pytest.raises(ValidationError):
            initiate_payment(order=free_order, callback_url="http://cb")

    order_ok, seats_ok = env["create_pending_order"]("ORD-SVC-OK", [2], final_amount=100000)
    fake_gw = MagicMock()
    fake_gw.request_payment.return_value = {
        "authority": "AUTH-OK-1",
        "payment_url": "https://sandbox.zarinpal.com/pg/StartPay/AUTH-OK-1",
        "code": "100",
        "message": "Success",
    }
    fake_gw.verify_payment.return_value = {
        "success": True,
        "code": "100",
        "ref_id": "555666",
        "card_pan": "6219****1111",
        "message": "Verified",
    }

    with schema_context(tenant.schema_name):
        init_res = initiate_payment(order=order_ok, callback_url="http://cb", gateway=fake_gw)
        assert init_res["authority"] == "AUTH-OK-1"

        with patch("payments.services.send_order_confirmation_task.delay") as mock_mail:
            tx = verify_payment(authority="AUTH-OK-1", gateway_status="OK", gateway=fake_gw)

        assert tx.status == "SUCCESS"
        assert tx.ref_id == "555666"
        order_ok.refresh_from_db()
        assert order_ok.status == "PAID"
        assert ShowtimeSeat.objects.get(id=seats_ok[0].id).status == "SOLD"
        mock_mail.assert_called_once_with(tenant.schema_name, order_ok.id)

        fake_gw.verify_payment.reset_mock()
        tx_again = verify_payment(authority="AUTH-OK-1", gateway_status="OK", gateway=fake_gw)
        assert tx_again.id == tx.id
        fake_gw.verify_payment.assert_not_called()

    order_nok, seats_nok = env["create_pending_order"]("ORD-SVC-NOK", [3], final_amount=100000)
    fake_gw_nok = MagicMock()
    fake_gw_nok.request_payment.return_value = {
        "authority": "AUTH-NOK-1",
        "payment_url": "https://sandbox.zarinpal.com/pg/StartPay/AUTH-NOK-1",
        "code": "100",
        "message": "Success",
    }

    with schema_context(tenant.schema_name):
        initiate_payment(order=order_nok, callback_url="http://cb", gateway=fake_gw_nok)
        tx_nok = verify_payment(authority="AUTH-NOK-1", gateway_status="NOK", gateway=fake_gw_nok)

        assert tx_nok.status == "FAILED"
        order_nok.refresh_from_db()
        assert order_nok.status == "CANCELLED"
        assert not Ticket.objects.filter(order=order_nok).exists()
        assert ShowtimeSeat.objects.get(id=seats_nok[0].id).status == "AVAILABLE"

        fake_gw_err = MagicMock()
        fake_gw_err.request_payment.side_effect = GatewayError("Gateway down", code="503")
        order_err = Order.objects.create(
            customer=env["customer"],
            order_number="ORD-SVC-ERR",
            status="PENDING",
            total_amount=100000,
            final_amount=100000,
        )
        with pytest.raises(ValidationError):
            initiate_payment(order=order_err, callback_url="http://cb", gateway=fake_gw_err)
        assert Transaction.objects.filter(
            order=order_err, status="FAILED", response_code="503"
        ).exists()
