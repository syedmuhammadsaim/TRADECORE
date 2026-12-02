from django.contrib import admin
from .models import (
    CashRegister, CashierShift, CashDrawerMovement, ParkedOrder,
    Sale, SaleItem, SalePayment, SaleReturn, SaleReturnItem,
    Quotation, SalesOrder, DeliveryChallan, CreditNote
)


class SaleItemInline(admin.TabularInline):
    model = SaleItem
    extra = 0


class SalePaymentInline(admin.TabularInline):
    model = SalePayment
    extra = 0


class SaleReturnItemInline(admin.TabularInline):
    model = SaleReturnItem
    extra = 0


@admin.register(CashRegister)
class CashRegisterAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'business', 'branch', 'warehouse', 'is_active')
    list_filter = ('is_active', 'business')
    search_fields = ('name', 'code')


@admin.register(CashierShift)
class CashierShiftAdmin(admin.ModelAdmin):
    list_display = ('register', 'cashier', 'status', 'opening_balance', 'expected_balance', 'closing_balance', 'discrepancy', 'opened_at')
    list_filter = ('status', 'business', 'opened_at')
    search_fields = ('register__name', 'cashier__email')


@admin.register(CashDrawerMovement)
class CashDrawerMovementAdmin(admin.ModelAdmin):
    list_display = ('shift', 'movement_type', 'amount', 'reason', 'created_by', 'created_at')
    list_filter = ('movement_type', 'business')


@admin.register(ParkedOrder)
class ParkedOrderAdmin(admin.ModelAdmin):
    list_display = ('reference_label', 'business', 'warehouse', 'customer', 'parked_by', 'created_at')
    list_filter = ('business',)


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('invoice_number', 'business', 'customer', 'warehouse', 'shift', 'total_amount', 'paid_amount', 'status', 'payment_status', 'sale_date')
    list_filter = ('status', 'payment_status', 'business')
    search_fields = ('invoice_number', 'customer__name', 'idempotency_key')
    inlines = [SaleItemInline, SalePaymentInline]


@admin.register(SalePayment)
class SalePaymentAdmin(admin.ModelAdmin):
    list_display = ('sale', 'payment_method', 'amount', 'reference_number', 'payment_date')
    list_filter = ('payment_method', 'payment_date')
    search_fields = ('sale__invoice_number', 'reference_number')


@admin.register(SaleReturn)
class SaleReturnAdmin(admin.ModelAdmin):
    list_display = ('return_number', 'sale', 'status', 'refund_amount', 'restock_inventory', 'approved_by', 'created_at')
    list_filter = ('status', 'restock_inventory', 'created_at')
    search_fields = ('return_number', 'sale__invoice_number')
    inlines = [SaleReturnItemInline]


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    list_display = ('quotation_number', 'customer', 'warehouse', 'status', 'total_amount', 'valid_until')
    list_filter = ('status', 'business')


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'customer', 'warehouse', 'status', 'total_amount', 'created_at')
    list_filter = ('status', 'business')


@admin.register(DeliveryChallan)
class DeliveryChallanAdmin(admin.ModelAdmin):
    list_display = ('challan_number', 'customer', 'warehouse', 'status', 'vehicle_number', 'dispatched_at')
    list_filter = ('status', 'business')


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    list_display = ('credit_note_number', 'customer', 'amount', 'status', 'created_at')
    list_filter = ('status', 'business')
