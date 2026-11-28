from django.db import models
from apps.common.models import TenantAwareModel

class Account(TenantAwareModel):
    ACCOUNT_TYPES = (
        ('asset', 'Asset (Cash, Bank, Receivables, Inventory)'),
        ('liability', 'Liability (Payables, Loans)'),
        ('equity', 'Equity (Capital, Retained Earnings)'),
        ('income', 'Revenue / Income'),
        ('expense', 'Expense / Operating Cost'),
    )

    code = models.CharField(max_length=50) # e.g. 1010 for Cash, 1020 for Bank
    name = models.CharField(max_length=150)
    account_type = models.CharField(max_length=20, choices=ACCOUNT_TYPES)
    opening_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['code']
        unique_together = ('business', 'code')

    def __str__(self):
        return f"{self.code} - {self.name} ({self.get_account_type_display().split()[0]})"

class ExpenseCategory(TenantAwareModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'Expense Categories'
        ordering = ['name']
        unique_together = ('business', 'name')

    def __str__(self):
        return self.name

class Expense(TenantAwareModel):
    PAYMENT_METHODS = (
        ('cash', 'Cash'),
        ('bank', 'Bank Transfer / Cheque'),
        ('card', 'Company Card'),
        ('other', 'Other'),
    )

    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='expenses')
    category = models.ForeignKey(ExpenseCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
    title = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    expense_date = models.DateField()
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    receipt = models.FileField(upload_to='expense_receipts/', null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-expense_date']

    def __str__(self):
        return f"{self.title}: {self.amount}"

class FinancialTransaction(TenantAwareModel):
    TRANSACTION_TYPES = (
        ('income', 'Income Inflow'),
        ('expense', 'Expense Outflow'),
        ('transfer', 'Internal Account Transfer'),
    )

    reference_number = models.CharField(max_length=100)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    from_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='debit_transactions', null=True, blank=True)
    to_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='credit_transactions', null=True, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    transaction_date = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-transaction_date']

    def __str__(self):
        return f"{self.reference_number} | {self.amount}"
