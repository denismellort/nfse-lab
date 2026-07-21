from django.contrib import admin

from apps.presets.models import Preset


@admin.register(Preset)
class PresetAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "active", "default_valor")
    list_filter = ("active", "company")
    search_fields = ("name", "company__name")
    autocomplete_fields = ("company",)
    fieldsets = (
        (None, {"fields": ("company", "name", "service_description")}),
        ("Valor", {"fields": ("default_valor",)}),
        (
            "Campos editáveis pelo cliente",
            {"fields": ("allow_edit_valor", "allow_edit_complemento")},
        ),
        ("Situação", {"fields": ("active",)}),
    )

    def get_readonly_fields(self, request, obj=None):
        # company só é editável na criação: depois, mover o preset entre
        # empresas violaria o isolamento das solicitações já criadas a
        # partir dele.
        if obj is not None:
            return ("company",)
        return ()
