from django.contrib import admin
from .models import Supplier

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'contact_person', 'business', 'email', 'phone', 'current_balance', 'is_active')
    list_filter = ('is_active', 'business')
    search_fields = ('company_name', 'contact_person', 'email', 'phone')
