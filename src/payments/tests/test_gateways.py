from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
import requests
from django.test import override_settings

from payments.gateways import GatewayError, ZarinpalGateway


@override_settings(
    ZARINPAL_MERCHANT_ID="test-merchant-id",
    ZARINPAL_SANDBOX=True,
    ZARINPAL_CURRENCY="IRT",
)
def test_zarinpal_gateway_request_and_verify():
    gw = ZarinpalGateway()
    assert "sandbox.zarinpal.com" in gw.request_url

    ok_resp = MagicMock()
    ok_resp.json.return_value = {
        "data": {"code": 100, "authority": "A000000001", "message": "Success"},
        "errors": [],
    }
    with patch("payments.gateways.requests.post", return_value=ok_resp) as mock_post:
        res = gw.request_payment(
            amount=Decimal("150000"),
            callback_url="http://pay.lvh.me/api/v1/payments/verify/",
            description="Test order",
            email="u@example.com",
        )
    assert res["authority"] == "A000000001"
    assert res["payment_url"].endswith("A000000001")
    assert mock_post.call_args.kwargs["json"]["metadata"] == {"email": "u@example.com"}

    err_resp = MagicMock()
    err_resp.json.return_value = {
        "data": [],
        "errors": {"code": -9, "message": "Validation error"},
    }
    with patch("payments.gateways.requests.post", return_value=err_resp):
        with pytest.raises(GatewayError) as exc_info:
            gw.request_payment(
                amount=Decimal("150000"), callback_url="http://cb", description="Fail"
            )
        assert exc_info.value.code == "-9"

    with patch("payments.gateways.requests.post", side_effect=requests.Timeout("timeout")):
        with pytest.raises(GatewayError):
            gw.request_payment(
                amount=Decimal("150000"),
                callback_url="http://cb",
                description="Timeout",
            )

    ver_ok = MagicMock()
    ver_ok.json.return_value = {
        "data": {
            "code": 100,
            "ref_id": 123456,
            "card_pan": "6037****9999",
            "message": "Verified",
        },
        "errors": [],
    }
    with patch("payments.gateways.requests.post", return_value=ver_ok):
        res_v = gw.verify_payment(amount=Decimal("150000"), authority="A000000001")
    assert res_v["success"] is True
    assert res_v["ref_id"] == "123456"

    ver_fail = MagicMock()
    ver_fail.json.return_value = {
        "data": [],
        "errors": {"code": -51, "message": "Session is not valid"},
    }
    with patch("payments.gateways.requests.post", return_value=ver_fail):
        res_f = gw.verify_payment(amount=Decimal("150000"), authority="A000000001")
    assert res_f["success"] is False
    assert res_f["code"] == "-51"
