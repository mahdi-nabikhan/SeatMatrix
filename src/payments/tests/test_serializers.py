import pytest
from django_tenants.utils import schema_context

from payments.api.v1.serializers import (
    PaymentRequestInputSerializer,
    TransactionSerializer,
)
from payments.models import Transaction


@pytest.mark.django_db(transaction=True)
def test_payment_serializers(setup_payment_env):
    env = setup_payment_env("test_pay_ser", "Pay Ser Cinema", "pay-ser.lvh.me")
    order, _ = env["create_pending_order"]("ORD-PAY-SER-0001", [0])

    assert PaymentRequestInputSerializer(data={"order_number": "ORD-PAY-SER-0001"}).is_valid()
    assert not PaymentRequestInputSerializer(data={}).is_valid()
    assert not PaymentRequestInputSerializer(data={"order_number": "A" * 21}).is_valid()

    with schema_context(env["tenant"].schema_name):
        tx = Transaction.objects.create(
            order=order,
            amount=100000,
            status="SUCCESS",
            authority="AUTH-123",
            ref_id="998877",
            card_pan="6037****1234",
            response_code="100",
            response_message="Verified",
        )
        data = TransactionSerializer(tx).data
        assert data["order_number"] == "ORD-PAY-SER-0001"
        assert data["order_status"] == "PENDING"
        assert data["status"] == "SUCCESS"
        assert data["ref_id"] == "998877"
