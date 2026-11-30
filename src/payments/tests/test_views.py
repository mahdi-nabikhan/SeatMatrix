from unittest.mock import patch

import pytest
from django.test import override_settings
from django_tenants.utils import schema_context
from rest_framework import status

from operations.models import ShowtimeSeat

from .conftest import payment_url


@override_settings(ZARINPAL_MERCHANT_ID="test-merchant", ZARINPAL_SANDBOX=True)
@pytest.mark.django_db(transaction=True)
def test_payment_request_and_verify_api_flow(setup_payment_env):
    env = setup_payment_env("test_pay_api", "Pay API Cinema", "pay-api.lvh.me")
    client = env["client"]
    tenant = env["tenant"]

    req_url = payment_url("payment-request")
    ver_url = payment_url("payment-verify")

    order, seats = env["create_pending_order"]("ORD-API-0001", [0], final_amount=100000)

    client.force_authenticate(user=env["non_customer"])
    assert (
        client.post(req_url, {"order_number": order.order_number}, format="json").status_code
        == status.HTTP_403_FORBIDDEN
    )

    client.force_authenticate(user=env["other_user"])
    assert (
        client.post(req_url, {"order_number": order.order_number}, format="json").status_code
        == status.HTTP_404_NOT_FOUND
    )

    client.force_authenticate(user=env["user"])
    with patch(
        "payments.gateways.ZarinpalGateway.request_payment",
        return_value={
            "authority": "AUTH-API-1",
            "payment_url": "https://sandbox.zarinpal.com/pg/StartPay/AUTH-API-1",
            "code": "100",
            "message": "Success",
        },
    ):
        res_req = client.post(req_url, {"order_number": order.order_number}, format="json")
    assert res_req.status_code == status.HTTP_200_OK
    assert res_req.data["authority"] == "AUTH-API-1"
    assert "payment_url" in res_req.data

    client.force_authenticate(user=None)
    assert client.get(ver_url).status_code == status.HTTP_400_BAD_REQUEST

    with (
        patch(
            "payments.gateways.ZarinpalGateway.verify_payment",
            return_value={
                "success": True,
                "code": "100",
                "ref_id": "777888",
                "card_pan": "6037****5555",
                "message": "Verified",
            },
        ),
        patch("payments.services.send_order_confirmation_task.delay") as mock_mail,
    ):
        res_ver = client.get(f"{ver_url}?Authority=AUTH-API-1&Status=OK")

    assert res_ver.status_code == status.HTTP_200_OK
    assert res_ver.data["status"] == "SUCCESS"
    assert res_ver.data["order_status"] == "PAID"
    assert res_ver.data["ref_id"] == "777888"
    mock_mail.assert_called_once()

    with schema_context(tenant.schema_name):
        assert ShowtimeSeat.objects.get(id=seats[0].id).status == "SOLD"

    order2, seats2 = env["create_pending_order"]("ORD-API-0002", [1], final_amount=100000)
    client.force_authenticate(user=env["user"])
    with patch(
        "payments.gateways.ZarinpalGateway.request_payment",
        return_value={
            "authority": "AUTH-API-2",
            "payment_url": "https://sandbox.zarinpal.com/pg/StartPay/AUTH-API-2",
            "code": "100",
            "message": "Success",
        },
    ):
        assert (
            client.post(req_url, {"order_number": order2.order_number}, format="json").status_code
            == status.HTTP_200_OK
        )

    client.force_authenticate(user=None)
    res_fail = client.get(f"{ver_url}?Authority=AUTH-API-2&Status=NOK")
    assert res_fail.status_code == status.HTTP_400_BAD_REQUEST
    assert res_fail.data["status"] == "FAILED"
    assert res_fail.data["order_status"] == "CANCELLED"
    with schema_context(tenant.schema_name):
        assert ShowtimeSeat.objects.get(id=seats2[0].id).status == "AVAILABLE"
