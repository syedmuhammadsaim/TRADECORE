from django.contrib import admin
from .models import Branch

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'business', 'city', 'manager', 'default_warehouse', 'is_main', 'is_active')
    list_filter = ('is_main', 'is_active', 'business')
    search_fields = ('name', 'code', 'city')
