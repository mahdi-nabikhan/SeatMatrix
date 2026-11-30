from django.contrib import admin

from notifications.models import InAppNotification, SMSLog


@admin.register(SMSLog)
class SMSLogAdmin(admin.ModelAdmin):
    """Read-only audit log admin for outbound SMS messages."""

    list_display = ("id", "phone_number", "provider", "status", "created_at")
    list_filter = ("status", "provider", "created_at")
    search_fields = ("phone_number", "message", "provider_response")
    ordering = ("-created_at",)
    readonly_fields = (
        "phone_number",
        "message",
        "provider",
        "status",
        "provider_response",
        "created_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(InAppNotification)
class InAppNotificationAdmin(admin.ModelAdmin):
    """Admin interface for user in-app notifications."""

    list_display = ("id", "user", "title", "is_read", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("user__username", "user__email", "title", "message")
    list_select_related = ("user",)
    raw_id_fields = ("user",)
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    actions = ("mark_as_read",)

    @admin.action(description="علامت‌گذاری به‌عنوان خوانده‌شده")
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
