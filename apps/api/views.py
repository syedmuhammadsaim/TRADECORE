from rest_framework import viewsets, filters
from .permissions import IsTenantMember
from .serializers import (
    ProductSerializer, CustomerSerializer, SupplierSerializer,
    WarehouseSerializer, SaleSerializer
)
from apps.products.models import Product
from apps.customers.models import Customer
from apps.suppliers.models import Supplier
from apps.inventory.models import Warehouse
from apps.sales.models import Sale

class ProductViewSet(viewsets.ModelViewSet):
    """
    API endpoint for viewing and managing products with strict tenant isolation.
    """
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
    """
    API endpoint for customer management.
    """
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
    """
    API endpoint for supplier management.
    """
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
    """
    API endpoint for storage locations and warehouses.
    """
    serializer_class = WarehouseSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code']
    ordering_fields = ['name', 'created_at']

    def get_queryset(self):
        return Warehouse.objects.filter(business=self.request.business)

    def perform_create(self, serializer):
        serializer.save(business=self.request.business)


class SaleViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API endpoint for sales transactions and invoice records.
    """
    serializer_class = SaleSerializer
    permission_classes = [IsTenantMember]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['invoice_number', 'customer__name']
    ordering_fields = ['sale_date', 'total_amount', 'created_at']

    def get_queryset(self):
        return Sale.objects.filter(business=self.request.business).prefetch_related('items', 'customer')
