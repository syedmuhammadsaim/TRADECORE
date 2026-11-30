from django.contrib import admin
from .models import Plan, Subscription, SubscriptionInvoice

@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'price_monthly', 'price_yearly', 'max_users', 'max_products', 'is_active', 'is_popular')
    list_filter = ('is_active', 'is_popular')
    search_fields = ('name', 'slug')

@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('business', 'plan', 'status', 'billing_cycle', 'start_date', 'end_date', 'auto_renew')
    list_filter = ('status', 'billing_cycle', 'auto_renew')
    search_fields = ('business__name', 'plan__name')

@admin.register(SubscriptionInvoice)
class SubscriptionInvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'business', 'plan_name', 'amount', 'billing_cycle', 'status', 'paid_at')
    list_filter = ('status', 'billing_cycle')
    search_fields = ('invoice_number', 'business__name')
