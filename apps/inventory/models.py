from decimal import Decimal
from django.db import models
from django.utils import timezone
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
    COSTING_METHODS = (
        ('fifo', 'FIFO (First-In, First-Out)'),
        ('weighted_avg', 'Weighted Average Cost'),
    )

    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='stocks')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='stocks')
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    reserved_quantity = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    min_stock_level = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('5.00'))
    max_stock_level = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('100.00'))
    costing_method = models.CharField(max_length=20, choices=COSTING_METHODS, default='weighted_avg')
    weighted_avg_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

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


class ProductBatch(TenantAwareModel):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='batches')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='batches')
    batch_number = models.CharField(max_length=100, db_index=True)
    lot_number = models.CharField(max_length=100, blank=True)
    manufacturing_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True, db_index=True)
    quantity = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    is_damaged = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['expiry_date', 'created_at']
        unique_together = ('business', 'warehouse', 'product', 'batch_number')

    def __str__(self):
        return f"{self.product.name} | Batch {self.batch_number} ({self.quantity})"

    @property
    def is_expired(self):
        return bool(self.expiry_date and self.expiry_date < timezone.now().date())


class SerialNumber(TenantAwareModel):
    STATUS_CHOICES = (
        ('in_stock', 'In Stock'),
        ('reserved', 'Reserved'),
        ('sold', 'Sold'),
        ('damaged', 'Damaged'),
        ('returned', 'Returned'),
    )

    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='serial_numbers')
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='serial_numbers')
    batch = models.ForeignKey(ProductBatch, on_delete=models.SET_NULL, null=True, blank=True, related_name='serials')
    serial_number = models.CharField(max_length=120, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_stock', db_index=True)
    sale = models.ForeignKey('sales.Sale', on_delete=models.SET_NULL, null=True, blank=True, related_name='serial_numbers')
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('business', 'serial_number')

    def __str__(self):
        return f"{self.product.sku} - SN: {self.serial_number} ({self.status})"


class StockReservation(TenantAwareModel):
    STATUS_CHOICES = (
        ('active', 'Active'),
        ('fulfilled', 'Fulfilled'),
        ('released', 'Released'),
    )

    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='reservations')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='reservations')
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    reference_type = models.CharField(max_length=40, default='sales_order')
    reference_id = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active', db_index=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class StockTransferRequest(TenantAwareModel):
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved & Transferred'),
        ('rejected', 'Rejected'),
    )

    transfer_number = models.CharField(max_length=60, db_index=True)
    from_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='outgoing_transfers')
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='incoming_transfers')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    notes = models.TextField(blank=True)
    requested_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='requested_transfers')
    approved_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_transfers')
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class StockCount(TenantAwareModel):
    STATUS_CHOICES = (
        ('draft', 'In Progress'),
        ('reconciled', 'Reconciled'),
    )

    count_number = models.CharField(max_length=60, db_index=True)
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name='stock_counts')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_counts')
    reconciled_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='reconciled_counts')
    reconciled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class StockCountItem(models.Model):
    stock_count = models.ForeignKey(StockCount, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    system_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    counted_quantity = models.DecimalField(max_digits=12, decimal_places=2)
    variance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))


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
        ('expired_writeoff', 'Expired Stock Write-Off'),
        ('opening', 'Opening Stock Entry'),
    )

    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='stock_movements')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='stock_movements')
    movement_type = models.CharField(max_length=30, choices=MOVEMENT_TYPES)
    quantity_change = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    reference_id = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.sku} | {self.get_movement_type_display()} | {self.quantity_change}"
