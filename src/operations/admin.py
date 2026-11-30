from django.contrib import admin

from operations.models import (
    Address,
    CinemaBranch,
    CinemaBranchImage,
    Hall,
    HallImage,
    Seat,
    Showtime,
    ShowtimeSeat,
)


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("id", "province", "city", "postal_code")
    list_filter = ("province", "city")
    search_fields = ("province", "city", "full_address", "postal_code")


class CinemaBranchImageInline(admin.TabularInline):
    model = CinemaBranchImage
    extra = 1
    readonly_fields = ("uploaded_at",)


@admin.register(CinemaBranch)
class CinemaBranchAdmin(admin.ModelAdmin):
    list_display = ("id", "branch_name", "phone_number", "is_active")
    list_filter = ("is_active",)
    search_fields = ("branch_name", "phone_number", "address__city")
    list_select_related = ("address",)
    raw_id_fields = ("address",)
    filter_horizontal = ("branch_admins",)
    inlines = (CinemaBranchImageInline,)


class HallImageInline(admin.TabularInline):
    model = HallImage
    extra = 1
    readonly_fields = ("uploaded_at",)


@admin.register(Hall)
class HallAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "branch", "hall_type", "capacity", "is_active")
    list_filter = ("hall_type", "is_active", "branch")
    search_fields = ("name", "branch__branch_name")
    list_select_related = ("branch",)
    raw_id_fields = ("branch",)
    inlines = (HallImageInline,)


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ("id", "hall", "row_label", "seat_number", "is_vip")
    list_filter = ("is_vip", "hall")
    search_fields = ("hall__name", "row_label")
    list_select_related = ("hall", "hall__branch")
    raw_id_fields = ("hall",)


@admin.register(Showtime)
class ShowtimeAdmin(admin.ModelAdmin):
    list_display = ("id", "movie", "hall", "start_time", "base_price")
    list_filter = ("start_time", "hall")
    search_fields = ("movie__title", "hall__name")
    list_select_related = ("movie", "hall", "hall__branch")
    raw_id_fields = ("movie", "hall")
    ordering = ("-start_time",)


@admin.register(ShowtimeSeat)
class ShowtimeSeatAdmin(admin.ModelAdmin):
    list_display = ("id", "showtime", "seat", "status")
    list_filter = ("status",)
    search_fields = ("showtime__movie__title", "seat__row_label")
    list_select_related = ("showtime", "showtime__movie", "seat", "seat__hall")
    raw_id_fields = ("showtime", "seat")
