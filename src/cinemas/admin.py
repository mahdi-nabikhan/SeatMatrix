from django.contrib import admin
from django_tenants.admin import TenantAdminMixin

from cinemas.models import Cinema, CinemaDomain, Movie, MovieImage


class CinemaDomainInline(admin.TabularInline):
    model = CinemaDomain
    extra = 1


@admin.register(Cinema)
class CinemaAdmin(TenantAdminMixin, admin.ModelAdmin):
    """Multi-tenant Cinema admin with inline domain management."""

    list_display = ("id", "name", "schema_name", "manager", "created_at")
    search_fields = ("name", "schema_name", "manager__user__username")
    list_select_related = ("manager", "manager__user")
    raw_id_fields = ("manager",)
    readonly_fields = ("created_at",)
    inlines = (CinemaDomainInline,)


@admin.register(CinemaDomain)
class CinemaDomainAdmin(admin.ModelAdmin):
    list_display = ("id", "domain", "tenant", "is_primary")
    list_filter = ("is_primary",)
    search_fields = ("domain", "tenant__name", "tenant__schema_name")
    list_select_related = ("tenant",)
    raw_id_fields = ("tenant",)


class MovieImageInline(admin.TabularInline):
    model = MovieImage
    extra = 1
    readonly_fields = ("uploaded_at",)


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "genre",
        "duration_minutes",
        "is_active",
        "created_by_cinema",
        "created_at",
    )
    list_filter = ("genre", "is_active", "created_at")
    search_fields = ("title", "description")
    list_select_related = ("created_by_cinema",)
    raw_id_fields = ("created_by_cinema",)
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    inlines = (MovieImageInline,)


@admin.register(MovieImage)
class MovieImageAdmin(admin.ModelAdmin):
    list_display = ("id", "movie", "caption", "uploaded_at")
    search_fields = ("movie__title", "caption")
    list_select_related = ("movie",)
    raw_id_fields = ("movie",)
    readonly_fields = ("uploaded_at",)
