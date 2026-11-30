from unittest.mock import MagicMock, patch

import pytest
from django_tenants.utils import schema_context

from notifications.models import InAppNotification, SMSLog
from notifications.providers import BaseSMSProvider, MockSMSProvider
from notifications.services import send_ticket_purchase_notifications
from notifications.tasks import send_order_confirmation_task


@pytest.mark.django_db(transaction=True)
def test_notification_service_provider_and_celery_task(setup_notif_env):
    env = setup_notif_env('test_ntf_svc', 'Notif Svc Cinema', 'ntf-svc.lvh.me')
    tenant = env['tenant']


    with pytest.raises(NotImplementedError):
        BaseSMSProvider().send(phone_number='+989120000000', message='test')


    mock_res = MockSMSProvider().send(phone_number='+989120000000', message='test')
    assert mock_res['success'] is True


    pending_order = env['create_order']('ORD-NTF-PEND', [0], status='PENDING')
    empty_paid_order = env['create_order']('ORD-NTF-EMPTY', [], status='PAID')

    with schema_context(tenant.schema_name):
        send_ticket_purchase_notifications(order_id=pending_order.id)
        send_ticket_purchase_notifications(order_id=empty_paid_order.id)
        assert InAppNotification.objects.count() == 0
        assert SMSLog.objects.count() == 0


    paid_order = env['create_order']('ORD-NTF-PAID', [1, 2], status='PAID')
    send_order_confirmation_task(tenant.schema_name, paid_order.id)

    with schema_context(tenant.schema_name):
        notif = InAppNotification.objects.get(user=env['user1'])
        assert env['movie'].title in notif.title
        assert 'C2, C3' in notif.message
        assert paid_order.order_number in notif.message

        sms = SMSLog.objects.get(phone_number=env['user1'].phone_number)
        assert sms.status == 'SENT'
        assert sms.provider == 'MockSMS'


    order_fail_sms = env['create_order']('ORD-NTF-FAIL', [3], status='PAID')
    failing_provider = MagicMock()
    failing_provider.name = 'BrokenSMS'
    failing_provider.send.side_effect = RuntimeError('Provider timeout')

    with schema_context(tenant.schema_name):
        with patch('notifications.services.get_sms_provider', return_value=failing_provider):
            send_ticket_purchase_notifications(order_id=order_fail_sms.id)

        failed_sms = SMSLog.objects.get(provider='BrokenSMS')
        assert failed_sms.status == 'FAILED'
        assert 'Provider timeout' in failed_sms.provider_response