from django.db import models
from apps.common.models import TenantAwareModel

class Warehouse(TenantAwareModel):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('business', 'code')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"

class Stock(TenantAwareModel):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='stocks')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='stocks')
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    reserved_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('warehouse', 'product')
        indexes = [
            models.Index(fields=['warehouse', 'product']),
        ]

    def __str__(self):
        return f"{self.product.name} @ {self.warehouse.name}: {self.quantity}"

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity

class StockMovement(TenantAwareModel):
    MOVEMENT_TYPES = (
        ('purchase', 'Purchase Receiving'),
        ('sale', 'Sales Dispatch'),
        ('sale_return', 'Customer Return'),
        ('purchase_return', 'Supplier Return'),
        ('transfer_in', 'Inter-Branch Transfer In'),
        ('transfer_out', 'Inter-Branch Transfer Out'),
        ('adjustment_add', 'Stock Adjustment (Found/Surplus)'),
        ('adjustment_sub', 'Stock Adjustment (Damaged/Lost)'),
        ('opening', 'Opening Stock Entry'),
    )

    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='stock_movements')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_TYPES)
    quantity_change = models.DecimalField(max_digits=12, decimal_places=2) # Positive for additions, negative for deductions
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    reference_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.sku} | {self.get_movement_type_display()} | {self.quantity_change}"
