from django.contrib import admin
from .models import Purchase, PurchaseItem, PurchasePayment

class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0

@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('purchase_number', 'business', 'supplier', 'warehouse', 'total_amount', 'paid_amount', 'status', 'payment_status', 'purchase_date')
    list_filter = ('status', 'payment_status', 'business')
    search_fields = ('purchase_number', 'supplier__company_name')
    inlines = [PurchaseItemInline]

@admin.register(PurchasePayment)
class PurchasePaymentAdmin(admin.ModelAdmin):
    list_display = ('purchase', 'payment_method', 'amount', 'reference_number', 'payment_date')
    list_filter = ('payment_method',)
    search_fields = ('purchase__purchase_number', 'reference_number')
