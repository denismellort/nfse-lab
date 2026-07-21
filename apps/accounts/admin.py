from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.forms import PortalUserChangeForm, PortalUserCreationForm
from apps.accounts.models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    form = PortalUserChangeForm
    add_form = PortalUserCreationForm
    # Criação segura: o formulário só gera CLIENT comum (papel/permissões não são
    # expostos e são forçados em PortalUserCreationForm.save). Contadores são
    # criados por createsuperuser. O add_fieldsets fica no padrão do UserAdmin.
    add_fieldsets = UserAdmin.add_fieldsets
    fieldsets = UserAdmin.fieldsets + (("Portal", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_staff", "is_superuser")
    list_filter = UserAdmin.list_filter + ("role",)
    search_fields = ("username", "email")
