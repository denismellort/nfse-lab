from django.contrib import admin

from apps.presets.models import Preset


@admin.register(Preset)
class PresetAdmin(admin.ModelAdmin):
    list_display = ("name", "company", "active", "default_valor")
    list_filter = ("active", "company")
    search_fields = ("name", "company__name")
