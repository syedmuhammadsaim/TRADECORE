from django.contrib import admin
from .models import Category, Unit, Product, ProductVariant

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'business', 'slug', 'is_active')
    list_filter = ('is_active', 'business')
    search_fields = ('name', 'slug')

@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'short_name', 'business')
    search_fields = ('name', 'short_name')

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'business', 'category', 'purchase_price', 'selling_price', 'alert_quantity', 'is_active')
    list_filter = ('is_active', 'business', 'category')
    search_fields = ('name', 'sku', 'barcode')

@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('product', 'name', 'sku', 'additional_price', 'is_active')
    search_fields = ('product__name', 'name', 'sku')
