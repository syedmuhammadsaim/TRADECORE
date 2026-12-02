from django.contrib import admin
from .models import (
    Purchase, PurchaseItem, PurchasePayment, PurchaseRequisition,
    GoodsReceivedNote, SupplierReturn, DebitNote
)


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0


class PurchasePaymentInline(admin.TabularInline):
    model = PurchasePayment
    extra = 0


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ('purchase_number', 'business', 'supplier', 'warehouse', 'total_amount', 'paid_amount', 'status', 'approval_status', 'purchase_date')
    list_filter = ('status', 'payment_status', 'approval_status', 'business')
    search_fields = ('purchase_number', 'supplier__company_name')
    inlines = [PurchaseItemInline, PurchasePaymentInline]


@admin.register(PurchasePayment)
class PurchasePaymentAdmin(admin.ModelAdmin):
    list_display = ('purchase', 'payment_method', 'amount', 'reference_number', 'payment_date')
    list_filter = ('payment_method', 'payment_date')


@admin.register(PurchaseRequisition)
class PurchaseRequisitionAdmin(admin.ModelAdmin):
    list_display = ('requisition_number', 'business', 'warehouse', 'status', 'requested_by', 'created_at')
    list_filter = ('status', 'business')


@admin.register(GoodsReceivedNote)
class GoodsReceivedNoteAdmin(admin.ModelAdmin):
    list_display = ('grn_number', 'purchase', 'warehouse', 'received_by', 'received_at')
    list_filter = ('business',)


@admin.register(SupplierReturn)
class SupplierReturnAdmin(admin.ModelAdmin):
    list_display = ('return_number', 'purchase', 'supplier', 'total_amount', 'created_at')


@admin.register(DebitNote)
class DebitNoteAdmin(admin.ModelAdmin):
    list_display = ('debit_note_number', 'supplier', 'amount', 'status', 'created_at')
    list_filter = ('status', 'business')
