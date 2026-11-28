from django.db import models
from apps.common.models import TenantAwareModel

class Purchase(TenantAwareModel):
    STATUS_CHOICES = (
        ('received', 'Goods Received'),
        ('ordered', 'Ordered / Pending Delivery'),
        ('cancelled', 'Cancelled'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('paid', 'Fully Paid'),
        ('partial', 'Partially Paid'),
        ('unpaid', 'Unpaid / On Credit'),
    )

    purchase_number = models.CharField(max_length=100, db_index=True)
    supplier = models.ForeignKey('suppliers.Supplier', on_delete=models.PROTECT, related_name='purchases')
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.PROTECT, related_name='purchases')
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='received')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='paid')
    
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    shipping_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    
    notes = models.TextField(blank=True)
    purchase_date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-purchase_date']
        unique_together = ('business', 'purchase_number')

    def __str__(self):
        return f"{self.purchase_number} - {self.supplier.company_name} ({self.total_amount})"

    @property
    def due_amount(self):
        return max(0, self.total_amount - self.paid_amount)

class PurchaseItem(models.Model):
    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT, related_name='purchase_items')
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_cost = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.purchase.purchase_number} | {self.product.name} x {self.quantity}"

class PurchasePayment(models.Model):
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('bank_transfer', 'Bank Transfer / Wire'),
        ('card', 'Credit/Debit Card'),
        ('cheque', 'Cheque'),
        ('other', 'Other'),
    )

    purchase = models.ForeignKey(Purchase, on_delete=models.CASCADE, related_name='payments')
    payment_method = models.CharField(max_length=30, choices=PAYMENT_METHODS, default='bank_transfer')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.purchase.purchase_number} | {self.get_payment_method_display()}: {self.amount}"
