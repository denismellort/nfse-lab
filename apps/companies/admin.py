from django.contrib import admin

from apps.companies.models import ClientProfile, Company


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "cnpj", "active", "created_at")
    list_filter = ("active",)
    search_fields = ("name", "cnpj")


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company")
    search_fields = ("user__username", "company__name")
