from django.contrib import admin

from apps.service_requests.models import EmissionRequest, ReviewEvent


class ReviewEventInline(admin.TabularInline):
    model = ReviewEvent
    extra = 0
    readonly_fields = ("actor", "action", "note", "created_at")
    can_delete = False


@admin.register(EmissionRequest)
class EmissionRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "company", "preset", "status", "created_by", "created_at")
    list_filter = ("status", "company")
    search_fields = ("tomador", "company__name")
    inlines = [ReviewEventInline]


@admin.register(ReviewEvent)
class ReviewEventAdmin(admin.ModelAdmin):
    list_display = ("id", "request", "action", "actor", "created_at")
    list_filter = ("action",)
