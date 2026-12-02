from decimal import Decimal
from django.db import models
from django.db.models import Sum
from django.utils import timezone
from apps.common.models import TenantAwareModel


class CashRegister(TenantAwareModel):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=40, db_index=True)
    branch = models.ForeignKey(
        'branches.Branch', on_delete=models.SET_NULL, null=True, blank=True, related_name='registers'
    )
    warehouse = models.ForeignKey(
        'inventory.Warehouse', on_delete=models.SET_NULL, null=True, blank=True, related_name='registers'
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        unique_together = ('business', 'code')

    def __str__(self):
        return f"{self.name} ({self.code})"

    @property
    def active_shift(self):
        return self.shifts.filter(status='open').first()


class CashierShift(TenantAwareModel):
    STATUS_CHOICES = (
        ('open', 'Open'),
        ('closed', 'Closed'),
    )

    register = models.ForeignKey(CashRegister, on_delete=models.PROTECT, related_name='shifts')
    cashier = models.ForeignKey('accounts.User', on_delete=models.PROTECT, related_name='cashier_shifts')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open', db_index=True)

    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    expected_balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    closing_balance = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    discrepancy = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))

    opened_at = models.DateTimeField(default=timezone.now, db_index=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='closed_shifts'
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-opened_at']

    def __str__(self):
        return f"{self.register.name} | {self.cashier.email} ({self.get_status_display()})"

    def recalculate_expected_balance(self):
        cash_sales = SalePayment.objects.filter(
            sale__shift=self, payment_method='cash'
        ).aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')

        cash_in = self.drawer_movements.filter(
            movement_type='cash_in'
        ).aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')

        cash_out = self.drawer_movements.filter(
            movement_type__in=['cash_out', 'refund_cash']
        ).aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')

        self.expected_balance = (self.opening_balance + cash_sales + cash_in - cash_out).quantize(Decimal('0.01'))
        return self.expected_balance


class CashDrawerMovement(TenantAwareModel):
    MOVEMENT_TYPES = (
        ('opening', 'Opening Float'),
        ('cash_in', 'Cash In'),
        ('cash_out', 'Cash Out'),
        ('sale_cash', 'Cash Sale'),
        ('refund_cash', 'Cash Refund'),
        ('closing', 'Closing Count'),
    )

    shift = models.ForeignKey(CashierShift, on_delete=models.CASCADE, related_name='drawer_movements')
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPES, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reason = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_movement_type_display()} - {self.amount}"


class ParkedOrder(TenantAwareModel):
    register = models.ForeignKey(CashRegister, on_delete=models.SET_NULL, null=True, blank=True)
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.PROTECT)
    customer = models.ForeignKey('customers.Customer', on_delete=models.SET_NULL, null=True, blank=True)
    reference_label = models.CharField(max_length=120, default='Walk-in Hold')
    items_json = models.JSONField(default=list)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True)
    parked_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Parked: {self.reference_label} ({len(self.items_json)} items)"


class Sale(TenantAwareModel):
    STATUS_CHOICES = (
        ('completed', 'Completed'),
        ('pending', 'Pending / Draft'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('paid', 'Fully Paid'),
        ('partial', 'Partially Paid'),
        ('unpaid', 'Unpaid / On Credit'),
    )

    invoice_number = models.CharField(max_length=100, db_index=True)
    idempotency_key = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    customer = models.ForeignKey('customers.Customer', on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.PROTECT, related_name='sales')
    shift = models.ForeignKey(CashierShift, on_delete=models.SET_NULL, null=True, blank=True, related_name='sales')

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='paid')

    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    shipping_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    paid_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)

    discount_approved_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_discount_sales'
    )
    notes = models.TextField(blank=True)
    sale_date = models.DateTimeField(auto_now_add=True, db_index=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-sale_date']
        unique_together = ('business', 'invoice_number')

    def __str__(self):
        return f"{self.invoice_number} - {self.total_amount}"

    @property
    def due_amount(self):
        return max(Decimal('0.00'), self.total_amount - self.paid_amount)


class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT, related_name='sale_items')
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.sale.invoice_number} | {self.product.name} x {self.quantity}"


class SalePayment(models.Model):
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('card', 'Credit/Debit Card'),
        ('bank_transfer', 'Bank Wire / Transfer'),
        ('digital', 'Digital Wallet / QR'),
        ('cheque', 'Cheque'),
        ('other', 'Other'),
    )

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='payments')
    payment_method = models.CharField(max_length=30, choices=PAYMENT_METHODS, default='cash')
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.CharField(max_length=255, blank=True)
    payment_date = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.sale.invoice_number} | {self.get_payment_method_display()}: {self.amount}"


class SaleReturn(TenantAwareModel):
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved & Processed'),
        ('rejected', 'Rejected'),
    )

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='returns')
    return_number = models.CharField(max_length=100, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='approved', db_index=True)
    refund_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    restock_inventory = models.BooleanField(default=True)
    reason = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_sale_returns'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Return {self.return_number} for {self.sale.invoice_number}"


class SaleReturnItem(models.Model):
    sale_return = models.ForeignKey(SaleReturn, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    refund_subtotal = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.sale_return.return_number} | {self.product.name} x {self.quantity}"


class Quotation(TenantAwareModel):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('sent', 'Sent to Customer'),
        ('accepted', 'Accepted'),
        ('converted', 'Converted to Order'),
        ('expired', 'Expired'),
    )

    quotation_number = models.CharField(max_length=80, db_index=True)
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='quotations')
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', db_index=True)
    valid_until = models.DateField(null=True, blank=True)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('business', 'quotation_number')


class QuotationItem(models.Model):
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)


class SalesOrder(TenantAwareModel):
    STATUS_CHOICES = (
        ('pending', 'Pending Confirmation'),
        ('confirmed', 'Confirmed (Stock Reserved)'),
        ('dispatched', 'Dispatched'),
        ('completed', 'Completed / Invoiced'),
        ('cancelled', 'Cancelled'),
    )

    order_number = models.CharField(max_length=80, db_index=True)
    quotation = models.ForeignKey(Quotation, on_delete=models.SET_NULL, null=True, blank=True)
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='sales_orders')
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.PROTECT)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('business', 'order_number')


class SalesOrderItem(models.Model):
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)


class DeliveryChallan(TenantAwareModel):
    STATUS_CHOICES = (
        ('pending', 'Pending Dispatch'),
        ('dispatched', 'In Transit'),
        ('delivered', 'Delivered'),
    )

    challan_number = models.CharField(max_length=80, db_index=True)
    sales_order = models.ForeignKey(SalesOrder, on_delete=models.SET_NULL, null=True, blank=True, related_name='challans')
    sale = models.ForeignKey(Sale, on_delete=models.SET_NULL, null=True, blank=True, related_name='challans')
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT)
    warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.PROTECT)
    delivery_address = models.TextField(blank=True)
    vehicle_number = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    dispatched_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('business', 'challan_number')


class CreditNote(TenantAwareModel):
    STATUS_CHOICES = (
        ('issued', 'Issued'),
        ('applied', 'Applied to Balance'),
    )

    credit_note_number = models.CharField(max_length=80, db_index=True)
    customer = models.ForeignKey('customers.Customer', on_delete=models.PROTECT, related_name='credit_notes')
    sale = models.ForeignKey(Sale, on_delete=models.SET_NULL, null=True, blank=True)
    sale_return = models.ForeignKey(SaleReturn, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='issued')
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('business', 'credit_note_number')
