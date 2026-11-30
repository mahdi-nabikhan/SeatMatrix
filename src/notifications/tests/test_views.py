import pytest
from django_tenants.utils import schema_context
from rest_framework import status

from notifications.models import InAppNotification

from .conftest import notif_url


@pytest.mark.django_db(transaction=True)
def test_notification_list_and_mark_read_api(setup_notif_env):
    env = setup_notif_env("test_ntf_api", "Notif API Cinema", "ntf-api.lvh.me")
    client = env["client"]
    tenant = env["tenant"]

    list_url = notif_url("notification-list")

    assert client.get(list_url).status_code == status.HTTP_401_UNAUTHORIZED

    with schema_context(tenant.schema_name):
        n1 = InAppNotification.objects.create(
            user=env["user1"], title="First", message="M1", is_read=False
        )
        n2 = InAppNotification.objects.create(
            user=env["user1"], title="Second", message="M2", is_read=True
        )
        n_other = InAppNotification.objects.create(
            user=env["user2"], title="Other", message="M3", is_read=False
        )

    client.force_authenticate(user=env["user1"])
    res_list = client.get(list_url)
    assert res_list.status_code == status.HTTP_200_OK
    assert res_list.data["unread_count"] == 1
    assert len(res_list.data["results"]) == 2
    assert {item["id"] for item in res_list.data["results"]} == {n1.id, n2.id}

    read_url = notif_url("notification-read", pk=n1.id)
    res_read = client.post(read_url)
    assert res_read.status_code == status.HTTP_200_OK
    assert res_read.data["is_read"] is True

    res_list_after = client.get(list_url)
    assert res_list_after.data["unread_count"] == 0

    other_read_url = notif_url("notification-read", pk=n_other.id)
    assert client.post(other_read_url).status_code == status.HTTP_404_NOT_FOUND
