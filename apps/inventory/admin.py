from django.contrib import admin
from .models import Warehouse, Stock, StockMovement

@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'business', 'is_primary', 'is_active')
    list_filter = ('is_primary', 'is_active', 'business')
    search_fields = ('name', 'code')

@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'quantity', 'reserved_quantity', 'available_quantity')
    list_filter = ('warehouse', 'warehouse__business')
    search_fields = ('product__name', 'product__sku')

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'movement_type', 'quantity_change', 'balance_after', 'reference_id', 'created_at')
    list_filter = ('movement_type', 'warehouse', 'created_at')
    search_fields = ('product__name', 'product__sku', 'reference_id')
