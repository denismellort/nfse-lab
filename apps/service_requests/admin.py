from django.contrib import admin

from apps.service_requests.models import EmissionRequest, ReviewEvent


class ReviewEventInline(admin.TabularInline):
    """Histórico somente leitura: eventos só nascem via apps.service_requests.services."""

    model = ReviewEvent
    extra = 0
    readonly_fields = ("actor", "action", "note", "created_at")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(EmissionRequest)
class EmissionRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "company_name", "preset", "status", "created_by", "created_at")
    list_filter = ("status", "preset__company")
    search_fields = ("tomador", "preset__company__name")
    # O status só transita via apps.service_requests.services, nunca por edição
    # direta no Admin.
    readonly_fields = ("status",)
    inlines = [ReviewEventInline]

    @admin.display(description="empresa")
    def company_name(self, obj):
        return obj.company


@admin.register(ReviewEvent)
class ReviewEventAdmin(admin.ModelAdmin):
    """Histórico somente leitura: sem criação, edição ou exclusão manual."""

    list_display = ("id", "request", "action", "actor", "created_at")
    list_filter = ("action",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
