from django.contrib import admin

from profiles.models import Customer, Manager, Staff


@admin.register(Manager)
class ManagerAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "bank_iban")
    search_fields = ("user__username", "user__email", "bank_iban")
    list_select_related = ("user",)
    raw_id_fields = ("user",)


@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "cinema", "shift", "is_active")
    list_filter = ("shift", "is_active", "cinema")
    search_fields = ("user__username", "user__email", "cinema__name")
    list_select_related = ("user", "cinema")
    raw_id_fields = ("user", "cinema")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "firstname", "last_name", "loyalty_points")
    search_fields = ("user__username", "user__email", "firstname", "last_name")
    list_select_related = ("user",)
    raw_id_fields = ("user",)
