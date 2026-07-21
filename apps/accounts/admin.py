from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.forms import PortalUserChangeForm, PortalUserCreationForm
from apps.accounts.models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    form = PortalUserChangeForm
    add_form = PortalUserCreationForm
    # role e is_staff visíveis já na criação: a coerência entre eles é validada
    # pelo formulário (ver apps/accounts/forms.py).
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Portal", {"fields": ("role", "is_staff")}),
    )
    fieldsets = UserAdmin.fieldsets + (("Portal", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_staff")
    list_filter = UserAdmin.list_filter + ("role",)
    search_fields = ("username", "email")
