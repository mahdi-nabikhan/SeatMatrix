import pytest
from django_tenants.utils import schema_context

from notifications.api.v1.serializers import InAppNotificationSerializer
from notifications.models import InAppNotification


@pytest.mark.django_db(transaction=True)
def test_in_app_notification_serializer(setup_notif_env):
    env = setup_notif_env('test_ntf_ser', 'Notif Ser Cinema', 'ntf-ser.lvh.me')

    with schema_context(env['tenant'].schema_name):
        notif = InAppNotification.objects.create(
            user=env['user1'],
            title='Original Title',
            message='Original Message',
        )
        data = InAppNotificationSerializer(notif).data
        assert set(data.keys()) == {'id', 'title', 'message', 'is_read', 'created_at'}
        assert data['is_read'] is False

        
        ser = InAppNotificationSerializer(
            instance=notif,
            data={'title': 'Hacked', 'message': 'Hacked', 'is_read': True},
            partial=True,
        )
        assert ser.is_valid(), ser.errors
        updated = ser.save()
        assert updated.is_read is True
        assert updated.title == 'Original Title'
        assert updated.message == 'Original Message'