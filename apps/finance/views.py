from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Sum

from apps.accounts.permissions import business_required, role_required
from apps.sales.models import Sale, SaleItem
from .models import Account, Expense, ExpenseCategory, FinancialTransaction
from .forms import AccountForm, ExpenseForm, ExpenseCategoryForm

@login_required
@business_required
def accounts_overview(request):
    business = request.business
    accounts = Account.objects.for_business(business).filter(is_active=True)

    total_assets = accounts.filter(account_type='asset').aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    total_liabilities = accounts.filter(account_type='liability').aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    total_equity = accounts.filter(account_type='equity').aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')

    return render(request, 'finance/accounts.html', {
        'accounts': accounts,
        'total_assets': total_assets,
        'total_liabilities': total_liabilities,
        'total_equity': total_equity,
        'page_title': 'Chart of Accounts & Ledgers — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'accountant')
def account_create(request):
    business = request.business
    if request.method == 'POST':
        form = AccountForm(request.POST)
        if form.is_valid():
            acc = form.save(commit=False)
            acc.business = business
            acc.current_balance = acc.opening_balance
            acc.save()
            messages.success(request, f'Account "{acc.name}" added to ledger.')
            return redirect('finance:accounts')
    else:
        form = AccountForm()

    return render(request, 'finance/account_form.html', {
        'form': form,
        'page_title': 'Add New Financial Account — TRADECORE'
    })

@login_required
@business_required
def expense_list(request):
    business = request.business
    expenses = Expense.objects.for_business(business).select_related('account', 'category', 'created_by')

    paginator = Paginator(expenses, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    total_exp = expenses.aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')

    return render(request, 'finance/expenses.html', {
        'page_obj': page_obj,
        'total_exp': total_exp,
        'page_title': 'Expenses & Operational Costs — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'accountant', 'manager')
def expense_create(request):
    business = request.business
    if request.method == 'POST':
        form = ExpenseForm(request.POST, request.FILES, business=business)
        if form.is_valid():
            with transaction.atomic():
                exp = form.save(commit=False)
                exp.business = business
                exp.created_by = request.user
                exp.save()

                # Deduct from paying asset account
                account = exp.account
                account.current_balance -= exp.amount
                account.save(update_fields=['current_balance'])

                # Record transaction
                ref = f"EXP-{exp.id.hex[:8].upper()}"
                FinancialTransaction.objects.create(
                    business=business,
                    reference_number=ref,
                    transaction_type='expense',
                    from_account=account,
                    amount=exp.amount,
                    description=f"Expense: {exp.title}",
                    created_by=request.user
                )

                messages.success(request, f'Expense "{exp.title}" of {business.currency_symbol}{exp.amount} recorded.')
                return redirect('finance:expenses')
    else:
        # Default account if none exists
        if not Account.objects.for_business(business).filter(account_type='asset').exists():
            Account.objects.create(
                business=business,
                code='1010',
                name='Cash On Hand',
                account_type='asset',
                opening_balance=Decimal('0.00'),
                current_balance=Decimal('0.00')
            )
        form = ExpenseForm(business=business)

    return render(request, 'finance/expense_form.html', {
        'form': form,
        'page_title': 'Record New Expense — TRADECORE'
    })

@login_required
@business_required
def profit_and_loss(request):
    business = request.business

    # Total Sales Revenue
    revenue = Sale.objects.for_business(business).filter(status='completed').aggregate(
        tot=Sum('total_amount')
    )['tot'] or Decimal('0.00')

    # Total Cost of Goods Sold (COGS)
    sale_items = SaleItem.objects.filter(sale__business=business, sale__status='completed')
    cogs = Decimal('0.00')
    for si in sale_items.select_related('product'):
        cogs += si.quantity * si.product.purchase_price

    gross_profit = revenue - cogs

    # Total Operating Expenses
    total_expenses = Expense.objects.for_business(business).aggregate(
        tot=Sum('amount')
    )['tot'] or Decimal('0.00')

    net_profit = gross_profit - total_expenses

    return render(request, 'finance/pnl.html', {
        'revenue': revenue,
        'cogs': cogs,
        'gross_profit': gross_profit,
        'total_expenses': total_expenses,
        'net_profit': net_profit,
        'page_title': 'Profit & Loss Statement — TRADECORE'
    })
