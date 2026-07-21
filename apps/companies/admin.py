from django.contrib import admin

from apps.companies.forms import ClientProfileAdminForm
from apps.companies.models import ClientProfile, Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "cnpj", "active", "created_at")
    list_filter = ("active",)
    search_fields = ("name", "cnpj")


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    form = ClientProfileAdminForm
    list_display = ("user", "company")
    search_fields = ("user__username", "company__name")
    # `user` NÃO usa autocomplete: o AutocompleteJsonView ignora o queryset do
    # ModelForm e usaria o admin remoto (poderia sugerir ACCOUNTANT). O select
    # normal respeita o queryset filtrado (apenas CLIENT) do ClientProfileAdminForm.
    autocomplete_fields = ("company",)
