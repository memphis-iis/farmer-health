from django.contrib import admin

from .models import AuditLog
from .models import LandingMessage


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "actor", "action", "record_type", "record_id")
    list_filter = ("action", "record_type")
    readonly_fields = (
        "actor",
        "action",
        "record_type",
        "record_id",
        "timestamp",
        "ip_address",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(LandingMessage)
class LandingMessageAdmin(admin.ModelAdmin):
    list_display = ("text", "is_active", "start_date", "end_date")
    list_filter = ("is_active",)
    search_fields = ("text",)