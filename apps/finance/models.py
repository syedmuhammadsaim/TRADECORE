from decimal import Decimal
from django.db import models, transaction
from django.utils import timezone
from apps.common.models import TenantAwareModel


class Account(TenantAwareModel):
    ACCOUNT_TYPES = (
        ('asset', 'Asset (Cash, Bank, Receivables, Inventory)'),
        ('liability', 'Liability (Payables, Loans)'),
        ('equity', 'Equity (Capital, Retained Earnings)'),
        ('income', 'Revenue / Income'),
        ('expense', 'Expense / Operating Cost'),
    )

    code = models.CharField(max_length=50)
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


class CostCenter(TenantAwareModel):
    code = models.CharField(max_length=40)
    name = models.CharField(max_length=120)
    department = models.ForeignKey(
        'employees.Department', on_delete=models.SET_NULL, null=True, blank=True, related_name='cost_centers'
    )
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['code']
        unique_together = ('business', 'code')

    def __str__(self):
        return f"{self.code} - {self.name}"


class FiscalYear(TenantAwareModel):
    name = models.CharField(max_length=80)
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)
    closed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-start_date']
        unique_together = ('business', 'name')

    def __str__(self):
        return f"{self.name} ({'Closed' if self.is_closed else 'Open'})"


class AccountingPeriod(TenantAwareModel):
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='periods')
    name = models.CharField(max_length=80)
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)
    closed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['start_date']


class TaxRate(TenantAwareModel):
    name = models.CharField(max_length=80)
    code = models.CharField(max_length=30)
    rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        unique_together = ('business', 'code')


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
    cost_center = models.ForeignKey(CostCenter, on_delete=models.SET_NULL, null=True, blank=True, related_name='expenses')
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


class JournalEntry(TenantAwareModel):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('posted', 'Posted (Immutable)'),
    )

    entry_number = models.CharField(max_length=80, db_index=True)
    entry_date = models.DateField(default=timezone.now, db_index=True)
    reference = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft', db_index=True)
    posted_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='posted_journals'
    )
    posted_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        'accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_journals'
    )

    class Meta:
        ordering = ['-entry_date', '-created_at']
        unique_together = ('business', 'entry_number')

    def __str__(self):
        return f"{self.entry_number} ({self.get_status_display()})"

    @property
    def total_debit(self):
        return sum((line.debit for line in self.lines.all()), Decimal('0.00'))

    @property
    def total_credit(self):
        return sum((line.credit for line in self.lines.all()), Decimal('0.00'))

    def post(self, user):
        if self.status == 'posted':
            raise ValueError('Posted journal entries are immutable and cannot be re-posted or modified.')

        # Period / Fiscal Year lock check
        closed_period = AccountingPeriod.objects.for_business(self.business).filter(
            is_closed=True, start_date__lte=self.entry_date, end_date__gte=self.entry_date
        ).exists()
        closed_fy = FiscalYear.objects.for_business(self.business).filter(
            is_closed=True, start_date__lte=self.entry_date, end_date__gte=self.entry_date
        ).exists()
        if closed_period or closed_fy:
            raise ValueError('Cannot post journal entry into a closed accounting period or fiscal year.')

        lines = list(self.lines.select_related('account'))
        if len(lines) < 2:
            raise ValueError('A double-entry journal must contain at least 2 lines.')

        tot_dr = sum((l.debit for l in lines), Decimal('0.00')).quantize(Decimal('0.01'))
        tot_cr = sum((l.credit for l in lines), Decimal('0.00')).quantize(Decimal('0.01'))
        if tot_dr <= Decimal('0.00') or tot_dr != tot_cr:
            raise ValueError(f'Unbalanced journal entry: Total Debit ({tot_dr}) must equal Total Credit ({tot_cr}).')

        with transaction.atomic():
            for line in lines:
                acc = Account.objects.select_for_update().get(id=line.account_id)
                if acc.account_type in ('asset', 'expense'):
                    acc.current_balance += (line.debit - line.credit)
                else:
                    acc.current_balance += (line.credit - line.debit)
                acc.save(update_fields=['current_balance'])

            self.status = 'posted'
            self.posted_by = user
            self.posted_at = timezone.now()
            self.save(update_fields=['status', 'posted_by', 'posted_at'])


class JournalEntryLine(models.Model):
    journal_entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name='lines')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='journal_lines')
    cost_center = models.ForeignKey(CostCenter, on_delete=models.SET_NULL, null=True, blank=True)
    description = models.CharField(max_length=255, blank=True)
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))


class BankReconciliation(TenantAwareModel):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('reconciled', 'Reconciled'),
    )

    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='reconciliations')
    statement_date = models.DateField()
    statement_balance = models.DecimalField(max_digits=14, decimal_places=2)
    book_balance = models.DecimalField(max_digits=14, decimal_places=2)
    difference = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='reconciled')
    notes = models.TextField(blank=True)
    reconciled_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-statement_date']
