from rest_framework import serializers
from apps.products.models import Product, Category
from apps.customers.models import Customer
from apps.suppliers.models import Supplier
from apps.inventory.models import Warehouse, Stock
from apps.sales.models import Sale, SaleItem
from apps.purchases.models import Purchase
from apps.finance.models import Expense, JournalEntry
from apps.branches.models import Branch
from apps.employees.models import EmployeeProfile
from .models import WebhookEndpoint


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'is_active', 'created_at']
        read_only_fields = ['id', 'slug', 'created_at']


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source='category.name')
    unit_name = serializers.ReadOnlyField(source='unit.name')

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'sku', 'barcode', 'description',
            'purchase_price', 'selling_price', 'tax_rate', 'discount_rate',
            'alert_quantity', 'category', 'category_name', 'unit', 'unit_name',
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            'id', 'name', 'customer_code', 'email', 'phone', 'company_name',
            'tax_number', 'address', 'city', 'credit_limit', 'current_balance',
            'loyalty_points', 'notes', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'current_balance', 'loyalty_points', 'created_at', 'updated_at']


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = [
            'id', 'company_name', 'contact_person', 'email', 'phone',
            'tax_number', 'address', 'city', 'current_balance',
            'notes', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'current_balance', 'created_at', 'updated_at']


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = [
            'id', 'name', 'code', 'address', 'is_primary', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class StockSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source='product.name')
    warehouse_name = serializers.ReadOnlyField(source='warehouse.name')

    class Meta:
        model = Stock
        fields = ['id', 'warehouse', 'warehouse_name', 'product', 'product_name', 'quantity', 'reserved_quantity', 'min_stock_level', 'max_stock_level']


class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.ReadOnlyField(source='product.name')

    class Meta:
        model = SaleItem
        fields = [
            'id', 'product', 'product_name', 'quantity', 'unit_price',
            'tax_rate', 'tax_amount', 'discount_amount', 'total_amount'
        ]
        read_only_fields = ['id', 'tax_amount', 'total_amount']


class SaleSerializer(serializers.ModelSerializer):
    items = SaleItemSerializer(many=True, read_only=True)
    customer_name = serializers.ReadOnlyField(source='customer.name')

    class Meta:
        model = Sale
        fields = [
            'id', 'invoice_number', 'customer', 'customer_name', 'sale_date',
            'subtotal', 'tax_amount', 'discount_amount', 'total_amount',
            'paid_amount', 'due_amount', 'status', 'payment_status',
            'items', 'created_at'
        ]
        read_only_fields = ['id', 'invoice_number', 'subtotal', 'tax_amount', 'discount_amount', 'total_amount', 'paid_amount', 'due_amount', 'created_at']


class PurchaseSerializer(serializers.ModelSerializer):
    supplier_name = serializers.ReadOnlyField(source='supplier.company_name')

    class Meta:
        model = Purchase
        fields = ['id', 'purchase_number', 'supplier', 'supplier_name', 'warehouse', 'status', 'payment_status', 'total_amount', 'paid_amount', 'purchase_date']


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ['id', 'title', 'amount', 'expense_date', 'payment_method', 'account', 'category', 'notes', 'created_at']
        read_only_fields = ['id', 'created_at']


class JournalEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = JournalEntry
        fields = ['id', 'entry_number', 'entry_date', 'reference', 'description', 'status', 'created_at']


class BranchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Branch
        fields = ['id', 'name', 'code', 'city', 'phone', 'is_active', 'created_at']
        read_only_fields = ['id', 'created_at']


class EmployeeSerializer(serializers.ModelSerializer):
    email = serializers.ReadOnlyField(source='user.email')
    full_name = serializers.ReadOnlyField(source='user.get_full_name')

    class Meta:
        model = EmployeeProfile
        fields = ['id', 'employee_id', 'email', 'full_name', 'designation', 'status', 'date_of_joining']


class WebhookEndpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = WebhookEndpoint
        fields = ['id', 'name', 'url', 'secret', 'events', 'is_active', 'created_at']
        read_only_fields = ['id', 'secret', 'created_at']
