from django.contrib import admin

from orders.models import Order, Ticket


class TicketInline(admin.TabularInline):
    model = Ticket
    extra = 0
    raw_id_fields = ("showtime_seat",)
    readonly_fields = ("ticket_code", "created_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order_number",
        "customer",
        "status",
        "total_amount",
        "discount_amount",
        "final_amount",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("order_number", "customer__user__username", "customer__user__email")
    list_select_related = ("customer", "customer__user")
    raw_id_fields = ("customer",)
    readonly_fields = ("order_number", "created_at", "updated_at")
    ordering = ("-created_at",)
    inlines = (TicketInline,)


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "ticket_code", "order", "showtime_seat", "price", "created_at")
    search_fields = ("ticket_code", "order__order_number")
    list_select_related = ("order", "showtime_seat", "showtime_seat__seat")
    raw_id_fields = ("order", "showtime_seat")
    readonly_fields = ("ticket_code", "created_at")
    ordering = ("-created_at",)
