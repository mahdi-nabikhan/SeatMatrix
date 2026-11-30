from rest_framework import serializers
from notifications.models import InAppNotification


class InAppNotificationSerializer(serializers.ModelSerializer):
    """Serialize an in-app notification with read-only metadata fields."""

    class Meta:
        model = InAppNotification
        fields = ["id", "title", "message", "is_read", "created_at"]
        read_only_fields = ["id", "title", "message", "created_at"]
