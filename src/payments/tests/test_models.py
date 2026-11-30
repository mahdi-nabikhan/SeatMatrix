import pytest
from django_tenants.utils import schema_context

from payments.models import Transaction


@pytest.mark.django_db(transaction=True)
def test_transaction_model_defaults_and_str(setup_payment_env):
    env = setup_payment_env("test_pay_mdl", "Pay Model Cinema", "pay-mdl.lvh.me")
    order, _ = env["create_pending_order"]("ORD-PAY-MDL-0001", [0])

    with schema_context(env["tenant"].schema_name):
        tx = Transaction.objects.create(order=order, amount=100000)
        assert tx.transaction_id is not None
        assert tx.status == "PENDING"
        assert tx.gateway_name == "ZarinPal"
        assert str(tx.transaction_id) in str(tx)
        assert order.order_number in str(tx)
