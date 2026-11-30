from django.contrib import admin

from payments.models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Read-only financial audit admin for payment gateway transactions."""

    list_display = (
        "id",
        "transaction_id",
        "order",
        "amount",
        "status",
        "gateway_name",
        "ref_id",
        "created_at",
    )
    list_filter = ("status", "gateway_name", "created_at")
    search_fields = (
        "transaction_id",
        "order__order_number",
        "authority",
        "ref_id",
        "card_pan",
    )
    list_select_related = ("order",)
    readonly_fields = (
        "transaction_id",
        "order",
        "amount",
        "status",
        "gateway_name",
        "authority",
        "ref_id",
        "card_pan",
        "response_code",
        "response_message",
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
