from django.contrib import admin
from .models import (
    Plan, Subscription, SubscriptionInvoice,
    PaymentGatewayConfig, SystemBackupLog, BackgroundJobLog
)


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'price_monthly', 'price_yearly', 'max_users', 'max_products', 'is_active')
    list_filter = ('is_active', 'is_popular')
    search_fields = ('name', 'slug')


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('business', 'plan', 'status', 'billing_cycle', 'auto_renew', 'end_date', 'grace_period_ends_at')
    list_filter = ('status', 'billing_cycle', 'plan', 'auto_renew')
    search_fields = ('business__name',)


@admin.register(SubscriptionInvoice)
class SubscriptionInvoiceAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'business', 'plan_name', 'amount', 'status', 'paid_at')
    list_filter = ('status', 'billing_cycle', 'paid_at')
    search_fields = ('invoice_number', 'business__name')


@admin.register(PaymentGatewayConfig)
class PaymentGatewayConfigAdmin(admin.ModelAdmin):
    list_display = ('provider', 'is_enabled', 'is_live_mode', 'credentials_verified')


@admin.register(SystemBackupLog)
class SystemBackupLogAdmin(admin.ModelAdmin):
    list_display = ('backup_file', 'size_bytes', 'status', 'verified', 'created_at')


@admin.register(BackgroundJobLog)
class BackgroundJobLogAdmin(admin.ModelAdmin):
    list_display = ('job_name', 'status', 'duration_ms', 'created_at')
    list_filter = ('status',)
