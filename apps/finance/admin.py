from django.contrib import admin
from .models import Account, ExpenseCategory, Expense, FinancialTransaction

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'account_type', 'current_balance', 'business', 'is_active')
    list_filter = ('account_type', 'is_active', 'business')
    search_fields = ('code', 'name')

@admin.register(ExpenseCategory)
class ExpenseCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'business')
    search_fields = ('name',)

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('title', 'amount', 'account', 'category', 'payment_method', 'expense_date', 'business')
    list_filter = ('payment_method', 'expense_date', 'business', 'category')
    search_fields = ('title', 'notes')

@admin.register(FinancialTransaction)
class FinancialTransactionAdmin(admin.ModelAdmin):
    list_display = ('reference_number', 'transaction_type', 'from_account', 'to_account', 'amount', 'transaction_date', 'business')
    list_filter = ('transaction_type', 'business')
    search_fields = ('reference_number', 'description')
