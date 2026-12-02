from django.contrib import admin
from .models import Customer, CustomerGroup


@admin.register(CustomerGroup)
class CustomerGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'business', 'discount_percentage')
    list_filter = ('business',)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('name', 'business', 'group', 'phone', 'email', 'credit_limit', 'current_balance', 'loyalty_points', 'is_active')
    list_filter = ('is_active', 'business', 'group')
    search_fields = ('name', 'phone', 'email', 'company_name')
