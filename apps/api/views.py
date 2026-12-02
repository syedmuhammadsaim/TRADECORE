from django.http import JsonResponse
from django.shortcuts import render
from rest_framework import viewsets, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny

from .permissions import IsTenantMember
from .models import WebhookEndpoint
from .serializers import (
    CategorySerializer, ProductSerializer, CustomerSerializer, SupplierSerializer,
    WarehouseSerializer, StockSerializer, SaleSerializer, PurchaseSerializer,
    ExpenseSerializer, JournalEntrySerializer, BranchSerializer, EmployeeSerializer,
    WebhookEndpointSerializer
)
from apps.products.models import Product, Category
from apps.customers.models import Customer
from apps.suppliers.models import Supplier
from apps.inventory.models import Warehouse, Stock
from apps.sales.models import Sale
from apps.purchases.models import Purchase
from apps.finance.models import Expense, JournalEntry
from apps.branches.models import Branch
from apps.employees.models import EmployeeProfile


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']

    def get_queryset(self):
        return Category.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'sku', 'barcode']
    ordering_fields = ['name', 'selling_price', 'created_at']

    def get_queryset(self):
        return Product.objects.filter(business=self.request.business).select_related('category', 'unit')

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class CustomerViewSet(viewsets.ModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'email', 'phone', 'company_name']
    ordering_fields = ['name', 'created_at', 'current_balance']

    def get_queryset(self):
        return Customer.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class SupplierViewSet(viewsets.ModelViewSet):
    serializer_class = SupplierSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['company_name', 'email', 'phone', 'contact_person']
    ordering_fields = ['company_name', 'created_at', 'current_balance']

    def get_queryset(self):
        return Supplier.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class WarehouseViewSet(viewsets.ModelViewSet):
    serializer_class = WarehouseSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code']
    ordering_fields = ['name', 'created_at']

    def get_queryset(self):
        return Warehouse.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class StockViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = StockSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter]
    search_fields = ['product__name', 'product__sku', 'warehouse__name']

    def get_queryset(self):
        return Stock.objects.filter(business=self.request.business).select_related('product', 'warehouse')


class SaleViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = SaleSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['invoice_number', 'customer__name']
    ordering_fields = ['sale_date', 'total_amount', 'created_at']

    def get_queryset(self):
        return Sale.objects.filter(business=self.request.business).prefetch_related('items', 'customer')


class PurchaseViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PurchaseSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter]
    search_fields = ['purchase_number', 'supplier__company_name']

    def get_queryset(self):
        return Purchase.objects.filter(business=self.request.business).select_related('supplier')


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter]
    search_fields = ['title']

    def get_queryset(self):
        return Expense.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business, created_by=self.request.user)


class JournalEntryViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = JournalEntrySerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        return JournalEntry.objects.filter(business=self.request.business)


class BranchViewSet(viewsets.ModelViewSet):
    serializer_class = BranchSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        return Branch.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EmployeeSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        return EmployeeProfile.objects.filter(business=self.request.business).select_related('user')


class WebhookEndpointViewSet(viewsets.ModelViewSet):
    serializer_class = WebhookEndpointSerializer
    permission_classes = [IsTenantMember]

    def get_queryset(self):
        return WebhookEndpoint.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


@api_view(['GET'])
@permission_classes([AllowAny])
def openapi_schema_view(request):
    """OpenAPI 3.0.3 Specification for TRADECORE Enterprise REST API v1."""
    endpoints = [
        ('categories', 'Categories'),
        ('products', 'Products'),
        ('customers', 'Customers'),
        ('suppliers', 'Suppliers'),
        ('warehouses', 'Warehouses'),
        ('stock', 'Inventory Stock'),
        ('sales', 'Sales & Invoices'),
        ('purchases', 'Purchases'),
        ('expenses', 'Expenses'),
        ('journals', 'Journal Entries'),
        ('branches', 'Branches'),
        ('employees', 'Employees'),
        ('webhooks', 'Webhooks'),
    ]
    paths = {}
    for slug, tag in endpoints:
        paths[f"/api/v1/{slug}/"] = {
            "get": {
                "tags": [tag],
                "summary": f"List {tag}",
                "responses": {"200": {"description": "Paginated tenant-isolated list"}}
            }
        }
    return JsonResponse({
        "openapi": "3.0.3",
        "info": {
            "title": "TRADECORE Enterprise ERP & POS API",
            "version": "1.0.0",
            "description": "Multi-tenant SaaS ERP & POS REST API with strict tenant isolation and rate limiting."
        },
        "paths": paths,
    })


def swagger_ui_view(request):
    return render(request, 'api/swagger.html', {'page_title': 'API Documentation (OpenAPI) — TRADECORE'})
