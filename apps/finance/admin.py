from django.contrib import admin
from .models import (
    Account, CostCenter, FiscalYear, AccountingPeriod, TaxRate,
    ExpenseCategory, Expense, FinancialTransaction,
    JournalEntry, JournalEntryLine, BankReconciliation
)


class JournalEntryLineInline(admin.TabularInline):
    model = JournalEntryLine
    extra = 2


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'account_type', 'current_balance', 'business', 'is_active')
    list_filter = ('account_type', 'is_active', 'business')
    search_fields = ('code', 'name')


@admin.register(CostCenter)
class CostCenterAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'business', 'is_active')
    list_filter = ('business', 'is_active')


@admin.register(FiscalYear)
class FiscalYearAdmin(admin.ModelAdmin):
    list_display = ('name', 'business', 'start_date', 'end_date', 'is_closed')
    list_filter = ('is_closed', 'business')


@admin.register(AccountingPeriod)
class AccountingPeriodAdmin(admin.ModelAdmin):
    list_display = ('name', 'fiscal_year', 'start_date', 'end_date', 'is_closed')
    list_filter = ('is_closed', 'business')


@admin.register(TaxRate)
class TaxRateAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'rate', 'business', 'is_active')


@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'business')
    search_fields = ('name',)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('title', 'amount', 'account', 'category', 'cost_center', 'payment_method', 'expense_date', 'business')
    list_filter = ('payment_method', 'expense_date', 'business', 'category')
    search_fields = ('title', 'notes')


@admin.register(FinancialTransaction)
class FinancialTransactionAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'transaction_type', 'from_account', 'to_account', 'amount', 'transaction_date', 'business')
    list_filter = ('transaction_type', 'business')
    search_fields = ('reference_number', 'description')


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ('entry_number', 'entry_date', 'reference', 'status', 'business', 'posted_by')
    list_filter = ('status', 'business', 'entry_date')
    inlines = [JournalEntryLineInline]


@admin.register(BankReconciliation)
class BankReconciliationAdmin(admin.ModelAdmin):
    list_display = ('account', 'statement_date', 'statement_balance', 'book_balance', 'difference', 'status')
    list_filter = ('status', 'business')
