from django.contrib import admin
from .models import User, LoginHistory


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('email', 'first_name', 'last_name', 'is_platform_admin', 'is_2fa_enabled', 'status', 'is_staff', 'created_at')
    list_filter = ('status', 'is_platform_admin', 'is_2fa_enabled', 'is_staff', 'is_active')
    search_fields = ('email', 'first_name', 'last_name', 'phone')
    ordering = ('-created_at',)


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    list_display = ('email_attempted', 'status', 'ip_address', 'timestamp')
    list_filter = ('status', 'timestamp')
    search_fields = ('email_attempted', 'ip_address')
