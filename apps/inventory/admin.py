from django.contrib import admin
from .models import (
    Warehouse, Stock, StockMovement, ProductBatch, SerialNumber,
    StockReservation, StockTransferRequest, StockCount, StockCountItem
)


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'business', 'is_primary', 'is_active')
    list_filter = ('is_primary', 'is_active', 'business')
    search_fields = ('name', 'code')


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'business', 'quantity', 'reserved_quantity', 'min_stock_level', 'max_stock_level', 'costing_method')
    list_filter = ('costing_method', 'business', 'warehouse')
    search_fields = ('product__name', 'product__sku', 'warehouse__name')


@admin.register(ProductBatch)
class ProductBatchAdmin(admin.ModelAdmin):
    list_display = ('batch_number', 'product', 'warehouse', 'quantity', 'expiry_date', 'is_damaged', 'is_active')
    list_filter = ('is_damaged', 'is_active', 'business')
    search_fields = ('batch_number', 'lot_number', 'product__name')


@admin.register(SerialNumber)
class SerialNumberAdmin(admin.ModelAdmin):
    list_display = ('serial_number', 'product', 'warehouse', 'status', 'sale')
    list_filter = ('status', 'business')
    search_fields = ('serial_number', 'product__name')


@admin.register(StockTransferRequest)
class StockTransferRequestAdmin(admin.ModelAdmin):
    list_display = ('transfer_number', 'from_warehouse', 'to_warehouse', 'product', 'quantity', 'status')
    list_filter = ('status', 'business')


@admin.register(StockCount)
class StockCountAdmin(admin.ModelAdmin):
    list_display = ('count_number', 'warehouse', 'status', 'reconciled_by', 'reconciled_at')
    list_filter = ('status', 'business')


@admin.register(StockReservation)
class StockReservationAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'quantity', 'reference_type', 'status')
    list_filter = ('status', 'business')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'movement_type', 'quantity_change', 'balance_after', 'reference_id', 'created_at')
    list_filter = ('movement_type', 'business', 'warehouse')
    search_fields = ('product__name', 'product__sku', 'reference_id')
