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
    """Somente inspeção: toda mutação de solicitação passa pelos serviços de
    domínio (criação do cliente, correção do cliente, aprovação/devolução do
    contador), nunca pelo Admin. Visualização normal é preservada."""

    list_display = ("id", "company", "preset", "status", "created_by", "created_at")
    list_filter = ("status", "company")
    search_fields = ("tomador", "company__name")
    readonly_fields = [field.name for field in EmissionRequest._meta.fields]
    inlines = [ReviewEventInline]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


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
