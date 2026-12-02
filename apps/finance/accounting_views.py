from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.permissions import business_required, role_required
from apps.sales.models import Sale, SalePayment
from apps.purchases.models import Purchase, PurchasePayment
from .models import (
    Account, CostCenter, FiscalYear, AccountingPeriod, TaxRate,
    Expense, FinancialTransaction, JournalEntry, JournalEntryLine, BankReconciliation
)


@login_required
@business_required
@role_required('owner', 'admin', 'accountant', 'manager')
def journal_entries(request):
    business = request.business
    accounts = Account.objects.for_business(business).filter(is_active=True)
    cost_centers = CostCenter.objects.for_business(business).filter(is_active=True)

    if request.method == 'POST':
        entry_date = request.POST.get('entry_date') or timezone.now().date().isoformat()
        reference = request.POST.get('reference', '').strip()
        description = request.POST.get('description', '').strip()
        action = request.POST.get('action', 'draft')

        account_ids = request.POST.getlist('account_id[]')
        debits = request.POST.getlist('debit[]')
        credits = request.POST.getlist('credit[]')
        line_descs = request.POST.getlist('line_desc[]')

        try:
            with transaction.atomic():
                cnt = JournalEntry.objects.for_business(business).count() + 1001
                je = JournalEntry.objects.create(
                    business=business, entry_number=f"JE-{cnt}",
                    entry_date=entry_date, reference=reference,
                    description=description, created_by=request.user
                )
                for acc_id, dr_str, cr_str, l_desc in zip(account_ids, debits, credits, line_descs):
                    if not acc_id:
                        continue
                    acc = Account.objects.for_business(business).get(id=acc_id)
                    dr = Decimal(dr_str or '0.00').quantize(Decimal('0.01'))
                    cr = Decimal(cr_str or '0.00').quantize(Decimal('0.01'))
                    if dr < 0 or cr < 0:
                        raise ValueError('Debit and Credit amounts cannot be negative.')
                    if dr > 0 or cr > 0:
                        JournalEntryLine.objects.create(
                            journal_entry=je, account=acc, description=l_desc, debit=dr, credit=cr
                        )
                if action == 'post':
                    je.post(request.user)
                    messages.success(request, f'Journal Entry {je.entry_number} posted to General Ledger.')
                else:
                    messages.success(request, f'Journal Entry {je.entry_number} saved as Draft.')
                return redirect('finance:journals')
        except Exception as e:
            messages.error(request, f'Journal Entry Error: {e}')

    entries = JournalEntry.objects.for_business(business).prefetch_related('lines__account')[:40]
    return render(request, 'finance/journals.html', {
        'entries': entries,
        'accounts': accounts,
        'cost_centers': cost_centers,
        'today': timezone.now().date().isoformat(),
        'page_title': 'Journal Entries (Double-Entry) — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'accountant')
def journal_post(request, entry_id):
    if request.method == 'POST':
        je = get_object_or_404(JournalEntry.objects.for_business(request.business), id=entry_id)
        try:
            je.post(request.user)
            messages.success(request, f'Journal Entry {je.entry_number} posted and locked.')
        except Exception as e:
            messages.error(request, str(e))
    return redirect('finance:journals')


@login_required
@business_required
def general_ledger(request):
    business = request.business
    account_id = request.GET.get('account')
    lines = JournalEntryLine.objects.filter(
        journal_entry__business=business, journal_entry__status='posted'
    ).select_related('journal_entry', 'account', 'cost_center').order_by('-journal_entry__entry_date')

    if account_id:
        lines = lines.filter(account_id=account_id)

    accounts = Account.objects.for_business(business).filter(is_active=True)
    return render(request, 'finance/ledger.html', {
        'lines': lines[:150],
        'accounts': accounts,
        'selected_account': account_id,
        'page_title': 'General Ledger — TRADECORE'
    })


@login_required
@business_required
def trial_balance(request):
    business = request.business
    accounts = Account.objects.for_business(business).filter(is_active=True)
    rows = []
    total_debit = Decimal('0.00')
    total_credit = Decimal('0.00')

    for acc in accounts:
        bal = acc.current_balance
        dr = Decimal('0.00')
        cr = Decimal('0.00')
        if acc.account_type in ('asset', 'expense'):
            if bal >= 0:
                dr = bal
            else:
                cr = abs(bal)
        else:
            if bal >= 0:
                cr = bal
            else:
                dr = abs(bal)
        total_debit += dr
        total_credit += cr
        rows.append({'account': acc, 'debit': dr, 'credit': cr})

    return render(request, 'finance/trial_balance.html', {
        'rows': rows,
        'total_debit': total_debit,
        'total_credit': total_credit,
        'is_balanced': total_debit == total_credit,
        'page_title': 'Trial Balance — TRADECORE'
    })


@login_required
@business_required
def balance_sheet(request):
    business = request.business
    accounts = Account.objects.for_business(business).filter(is_active=True)
    assets = accounts.filter(account_type='asset')
    liabilities = accounts.filter(account_type='liability')
    equities = accounts.filter(account_type='equity')

    total_assets = assets.aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    total_liabilities = liabilities.aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    total_equity = equities.aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')

    # Current Net Income from Income - Expense accounts
    income_bal = accounts.filter(account_type='income').aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    expense_bal = accounts.filter(account_type='expense').aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    retained_net = income_bal - expense_bal

    return render(request, 'finance/balance_sheet.html', {
        'assets': assets,
        'liabilities': liabilities,
        'equities': equities,
        'total_assets': total_assets,
        'total_liabilities': total_liabilities,
        'total_equity': total_equity,
        'retained_net': retained_net,
        'total_liab_equity': total_liabilities + total_equity + retained_net,
        'page_title': 'Balance Sheet — TRADECORE'
    })


@login_required
@business_required
def cash_flow_statement(request):
    business = request.business
    cash_inflows = SalePayment.objects.filter(sale__business=business).aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')
    supplier_outflows = PurchasePayment.objects.filter(purchase__business=business).aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')
    operating_expenses = Expense.objects.for_business(business).aggregate(tot=Sum('amount'))['tot'] or Decimal('0.00')
    net_cash_flow = cash_inflows - supplier_outflows - operating_expenses

    return render(request, 'finance/cash_flow.html', {
        'cash_inflows': cash_inflows,
        'supplier_outflows': supplier_outflows,
        'operating_expenses': operating_expenses,
        'net_cash_flow': net_cash_flow,
        'page_title': 'Cash Flow Statement — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'accountant')
def bank_reconciliation(request):
    business = request.business
    asset_accounts = Account.objects.for_business(business).filter(account_type='asset', is_active=True)

    if request.method == 'POST':
        acc = get_object_or_404(Account.objects.for_business(business), id=request.POST.get('account'))
        stmt_date = request.POST.get('statement_date') or timezone.now().date().isoformat()
        stmt_bal = Decimal(request.POST.get('statement_balance', '0') or '0').quantize(Decimal('0.01'))
        diff = (stmt_bal - acc.current_balance).quantize(Decimal('0.01'))

        BankReconciliation.objects.create(
            business=business, account=acc, statement_date=stmt_date,
            statement_balance=stmt_bal, book_balance=acc.current_balance,
            difference=diff, status='reconciled' if diff == 0 else 'pending',
            notes=request.POST.get('notes', ''), reconciled_by=request.user
        )
        messages.success(request, f'Bank reconciliation recorded (Difference: {business.currency_symbol}{diff}).')
        return redirect('finance:reconciliation')

    reconciliations = BankReconciliation.objects.for_business(business).select_related('account', 'reconciled_by')[:30]
    return render(request, 'finance/reconciliation.html', {
        'asset_accounts': asset_accounts,
        'reconciliations': reconciliations,
        'today': timezone.now().date().isoformat(),
        'page_title': 'Bank Reconciliation — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'accountant')
def fiscal_years_view(request):
    business = request.business
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        if name and start_date and end_date:
            fy = FiscalYear.objects.create(
                business=business, name=name, start_date=start_date, end_date=end_date
            )
            AccountingPeriod.objects.create(
                business=business, fiscal_year=fy, name=f"{name} Full Period",
                start_date=start_date, end_date=end_date
            )
            messages.success(request, f'Fiscal Year "{name}" created.')
            return redirect('finance:fiscal_years')

    years = FiscalYear.objects.for_business(business).prefetch_related('periods')
    return render(request, 'finance/fiscal_years.html', {
        'years': years,
        'page_title': 'Fiscal Years & Period Closing — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'accountant')
def close_fiscal_year(request, fy_id):
    if request.method == 'POST':
        fy = get_object_or_404(FiscalYear.objects.for_business(request.business), id=fy_id)
        if not fy.is_closed:
            fy.is_closed = True
            fy.closed_by = request.user
            fy.closed_at = timezone.now()
            fy.save(update_fields=['is_closed', 'closed_by', 'closed_at'])
            fy.periods.update(is_closed=True, closed_by=request.user, closed_at=timezone.now())
            messages.warning(request, f'Fiscal Year "{fy.name}" closed. Further postings to this period are locked.')
    return redirect('finance:fiscal_years')


@login_required
@business_required
def tax_and_cost_centers(request):
    business = request.business
    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'cost_center':
            code = request.POST.get('code', '').strip()
            name = request.POST.get('name', '').strip()
            if code and name:
                CostCenter.objects.get_or_create(business=business, code=code, defaults={'name': name})
                messages.success(request, f'Cost Center "{name}" added.')
        elif form_type == 'tax_rate':
            code = request.POST.get('code', '').strip()
            name = request.POST.get('name', '').strip()
            rate = Decimal(request.POST.get('rate', '0') or '0')
            if code and name:
                TaxRate.objects.get_or_create(business=business, code=code, defaults={'name': name, 'rate': rate})
                messages.success(request, f'Tax Rate "{name}" ({rate}%) added.')
        return redirect('finance:tax_centers')

    sales_tax = Sale.objects.for_business(business).filter(status='completed').aggregate(tot=Sum('tax_amount'))['tot'] or Decimal('0.00')
    purchase_tax = Purchase.objects.for_business(business).aggregate(tot=Sum('tax_amount'))['tot'] or Decimal('0.00')

    return render(request, 'finance/tax_centers.html', {
        'cost_centers': CostCenter.objects.for_business(business),
        'tax_rates': TaxRate.objects.for_business(business),
        'sales_tax': sales_tax,
        'purchase_tax': purchase_tax,
        'net_tax_liability': sales_tax - purchase_tax,
        'page_title': 'Tax Management & Cost Centers — TRADECORE'
    })


@login_required
@business_required
def payable_aging(request):
    business = request.business
    now = timezone.now()
    unpaid_pos = Purchase.objects.for_business(business).filter(
        payment_status__in=['partial', 'unpaid']
    ).select_related('supplier')

    rows = []
    totals = {'0_30': Decimal('0.00'), '31_60': Decimal('0.00'), '61_90': Decimal('0.00'), '90_plus': Decimal('0.00')}
    for po in unpaid_pos:
        due = po.due_amount
        if due <= 0:
            continue
        days = (now - po.purchase_date).days
        if days <= 30:
            bucket = '0-30 Days'
            totals['0_30'] += due
        elif days <= 60:
            bucket = '31-60 Days'
            totals['31_60'] += due
        elif days <= 90:
            bucket = '61-90 Days'
            totals['61_90'] += due
        else:
            bucket = '90+ Days'
            totals['90_plus'] += due
        rows.append({'purchase': po, 'days': days, 'bucket': bucket, 'due': due})

    return render(request, 'finance/payable_aging.html', {
        'rows': rows,
        'totals': totals,
        'page_title': 'Accounts Payable Aging — TRADECORE'
    })
