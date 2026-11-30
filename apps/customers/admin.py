from django.contrib import admin
from .models import Customer

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'customer_code', 'business', 'email', 'phone', 'company_name', 'current_balance', 'is_active')
    list_filter = ('is_active', 'business')
    search_fields = ('name', 'customer_code', 'email', 'phone', 'company_name')
