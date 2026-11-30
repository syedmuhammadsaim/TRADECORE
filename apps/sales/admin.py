from django.contrib import admin
from .models import Sale, SaleItem, SalePayment, SaleReturn, SaleReturnItem

class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0

class SalePaymentInline(admin.TabularInline):
    model = SalePayment
    extra = 0

class SaleReturnItemInline(admin.TabularInline):
    model = SaleReturnItem
    extra = 0

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'business', 'customer', 'warehouse', 'total_amount', 'paid_amount', 'status', 'payment_status', 'sale_date')
    list_filter = ('status', 'payment_status', 'business')
    search_fields = ('invoice_number', 'customer__name')
    inlines = [SaleItemInline, SalePaymentInline]

@admin.register(SalePayment)
class SalePaymentAdmin(admin.ModelAdmin):
    list_display = ('sale', 'payment_method', 'amount', 'reference_number', 'payment_date')
    list_filter = ('payment_method', 'payment_date')
    search_fields = ('sale__invoice_number', 'reference_number')

@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ('return_number', 'sale', 'refund_amount', 'restock_inventory', 'created_at')
    list_filter = ('restock_inventory', 'created_at')
    search_fields = ('return_number', 'sale__invoice_number')
    inlines = [SaleReturnItemInline]
