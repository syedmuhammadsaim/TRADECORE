from django.contrib import admin
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'business', 'user', 'action', 'module', 'ip_address')
    list_filter = ('action', 'module', 'timestamp')
    search_fields = ('description', 'ip_address', 'business__name', 'user__email')
    readonly_fields = ('business', 'user', 'action', 'module', 'description', 'ip_address', 'timestamp', 'created_at', 'updated_at')
    date_hierarchy = 'timestamp'
