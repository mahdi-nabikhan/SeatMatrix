from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import OTP, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Admin interface for custom email-authenticated User model."""

    ordering = ("email",)
    list_display = ("id", "username", "email", "phone_number", "is_staff", "is_active")
    list_filter = ("is_staff", "is_superuser", "is_active", "groups")
    search_fields = ("username", "email", "phone_number")
    readonly_fields = ("last_login",)

    fieldsets = (
        (None, {"fields": ("email", "username", "password")}),
        ("Contact", {"fields": ("phone_number",)}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Important dates", {"fields": ("last_login",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "username",
                    "phone_number",
                    "password1",
                    "password2",
                    "is_staff",
                    "is_active",
                ),
            },
        ),
    )


@admin.register(OTP)
class OTPAdmin(admin.ModelAdmin):
    """Read-only audit admin for one-time password records."""

    list_display = ("id", "user", "code", "is_used", "created_at")
    list_filter = ("is_used", "created_at")
    search_fields = ("user__username", "user__email", "user__phone_number", "code")
    list_select_related = ("user",)
    readonly_fields = ("user", "code", "is_used", "created_at")
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False
