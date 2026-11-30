from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'first_name', 'last_name', 'is_platform_admin', 'status', 'is_staff', 'created_at')
    list_filter = ('is_platform_admin', 'status', 'is_staff', 'is_superuser')
    search_fields = ('email', 'first_name', 'last_name', 'phone')
    ordering = ('-created_at',)
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'phone', 'avatar')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_platform_admin', 'status', 'groups', 'user_permissions')}),
        ('Audit Info', {'fields': ('failed_login_attempts', 'last_login_ip', 'last_login', 'date_joined')}),
    )
    readonly_fields = ('last_login', 'date_joined')
