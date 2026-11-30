from django.contrib import admin

from promotions.models import Coupon, DiscountRule


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    """Admin interface for tenant-scoped promotional coupons."""

    list_display = (
        "id",
        "code",
        "discount_percentage",
        "max_discount_amount",
        "used_count",
        "capacity",
        "valid_from",
        "valid_to",
        "is_active",
    )
    list_filter = ("is_active", "valid_from", "valid_to")
    search_fields = ("code",)
    readonly_fields = ("used_count",)
    ordering = ("-id",)
    actions = ("activate_coupons", "deactivate_coupons")

    @admin.action(description="فعال‌سازی کدهای تخفیف انتخاب‌شده")
    def activate_coupons(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="غیرفعال‌سازی کدهای تخفیف انتخاب‌شده")
    def deactivate_coupons(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(DiscountRule)
class DiscountRuleAdmin(admin.ModelAdmin):
    """Admin interface for automatic weekday/general discount rules."""

    list_display = ("id", "name", "discount_percentage", "day_of_week", "is_active")
    list_filter = ("is_active", "day_of_week")
    search_fields = ("name",)
    ordering = ("-id",)
