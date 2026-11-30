import pytest
from django_tenants.utils import schema_context

from notifications.models import InAppNotification, SMSLog


@pytest.mark.django_db(transaction=True)
def test_sms_log_and_in_app_notification_models(setup_notif_env):
    env = setup_notif_env("test_ntf_mdl", "Notif Model Cinema", "ntf-mdl.lvh.me")

    with schema_context(env["tenant"].schema_name):
        sms = SMSLog.objects.create(phone_number="+989120000000", message="Hello")
        assert sms.status == "PENDING"
        assert sms.provider == "Kavenegar"
        assert str(sms) == "SMS to +989120000000 | PENDING"

        notif = InAppNotification.objects.create(
            user=env["user1"],
            title="تایید خرید",
            message="بلیت شما صادر شد.",
        )
        assert notif.is_read is False
        assert str(notif) == f'Notif for {env["user1"].username}: تایید خرید'
