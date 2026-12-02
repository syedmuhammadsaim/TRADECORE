from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.permissions import business_required, role_required
from apps.branches.models import Branch
from apps.inventory.models import Warehouse
from .models import CashRegister, CashierShift, CashDrawerMovement, Sale, SalePayment


@login_required
@business_required
def register_list(request):
    business = request.business

    # Ensure at least one default register exists for immediate usability
    if not CashRegister.objects.for_business(business).exists():
        default_wh = Warehouse.objects.for_business(business).filter(is_active=True).first()
        default_br = Branch.objects.for_business(business).filter(is_active=True).first()
        CashRegister.objects.create(
            business=business,
            name='Main POS Counter',
            code='REG-01',
            warehouse=default_wh,
            branch=default_br,
        )

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        code = request.POST.get('code', '').strip()
        warehouse_id = request.POST.get('warehouse') or None
        branch_id = request.POST.get('branch') or None

        if not name or not code:
            messages.error(request, 'Register name and code are required.')
        elif CashRegister.objects.for_business(business).filter(code=code).exists():
            messages.error(request, f'Register code "{code}" already exists.')
        else:
            wh = Warehouse.objects.for_business(business).filter(id=warehouse_id).first() if warehouse_id else None
            br = Branch.objects.for_business(business).filter(id=branch_id).first() if branch_id else None
            CashRegister.objects.create(
                business=business, name=name, code=code, warehouse=wh, branch=br
            )
            messages.success(request, f'Cash Register "{name}" created.')
            return redirect('sales:registers')

    registers = CashRegister.objects.for_business(business).select_related('warehouse', 'branch').prefetch_related('shifts')
    recent_shifts = CashierShift.objects.for_business(business).select_related('register', 'cashier')[:15]
    warehouses = Warehouse.objects.for_business(business).filter(is_active=True)
    branches = Branch.objects.for_business(business).filter(is_active=True)

    return render(request, 'sales/registers.html', {
        'registers': registers,
        'recent_shifts': recent_shifts,
        'warehouses': warehouses,
        'branches': branches,
        'page_title': 'Cash Registers & Shifts — TRADECORE'
    })


@login_required
@business_required
def shift_open(request, register_id):
    business = request.business
    register = get_object_or_404(CashRegister.objects.for_business(business), id=register_id)

    if register.shifts.filter(status='open').exists():
        messages.warning(request, f'Register "{register.name}" already has an open shift.')
        active = register.shifts.filter(status='open').first()
        return redirect('sales:shift_detail', shift_id=active.id)

    if request.method == 'POST':
        try:
            opening_balance = Decimal(str(request.POST.get('opening_balance', '0.00') or '0.00')).quantize(Decimal('0.01'))
            if opening_balance < 0:
                raise ValueError('Opening balance cannot be negative.')
        except Exception:
            messages.error(request, 'Invalid opening balance amount.')
            return redirect('sales:registers')

        with transaction.atomic():
            shift = CashierShift.objects.create(
                business=business,
                register=register,
                cashier=request.user,
                opening_balance=opening_balance,
                expected_balance=opening_balance,
                notes=request.POST.get('notes', '').strip()
            )
            if opening_balance > 0:
                CashDrawerMovement.objects.create(
                    business=business,
                    shift=shift,
                    movement_type='opening',
                    amount=opening_balance,
                    reason='Shift Opening Float',
                    created_by=request.user
                )
            messages.success(request, f'Shift opened on {register.name} with float {business.currency_symbol}{opening_balance}.')
            return redirect('sales:shift_detail', shift_id=shift.id)

    return redirect('sales:registers')


@login_required
@business_required
def shift_detail(request, shift_id):
    business = request.business
    shift = get_object_or_404(
        CashierShift.objects.for_business(business).select_related('register', 'cashier', 'closed_by'),
        id=shift_id
    )
    shift.recalculate_expected_balance()
    if shift.status == 'open':
        shift.save(update_fields=['expected_balance'])

    sales = Sale.objects.for_business(business).filter(shift=shift).select_related('customer')
    movements = shift.drawer_movements.select_related('created_by')

    # Payment method breakdown for Shift-wise Sales Report
    payment_summary = SalePayment.objects.filter(sale__shift=shift).values('payment_method').annotate(
        total=Sum('amount')
    )
    payment_totals = {row['payment_method']: row['total'] for row in payment_summary}
    total_sales_amount = sales.aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')

    return render(request, 'sales/shift_detail.html', {
        'shift': shift,
        'sales': sales,
        'movements': movements,
        'payment_totals': payment_totals,
        'total_sales_amount': total_sales_amount,
        'page_title': f'Shift Report ({shift.register.name}) — TRADECORE'
    })


@login_required
@business_required
def drawer_movement_create(request, shift_id):
    business = request.business
    shift = get_object_or_404(CashierShift.objects.for_business(business), id=shift_id)

    if shift.status != 'open':
        messages.error(request, 'Cannot record drawer movement on a closed shift.')
        return redirect('sales:shift_detail', shift_id=shift.id)

    if request.method == 'POST':
        m_type = request.POST.get('movement_type')
        reason = request.POST.get('reason', '').strip()
        if m_type not in ('cash_in', 'cash_out'):
            messages.error(request, 'Invalid drawer movement type.')
            return redirect('sales:shift_detail', shift_id=shift.id)

        try:
            amount = Decimal(str(request.POST.get('amount', '0.00'))).quantize(Decimal('0.01'))
            if amount <= 0:
                raise ValueError('Amount must be positive.')
        except Exception:
            messages.error(request, 'Please enter a valid positive amount.')
            return redirect('sales:shift_detail', shift_id=shift.id)

        with transaction.atomic():
            CashDrawerMovement.objects.create(
                business=business,
                shift=shift,
                movement_type=m_type,
                amount=amount,
                reason=reason or ('Cash In' if m_type == 'cash_in' else 'Cash Out'),
                created_by=request.user
            )
            shift.recalculate_expected_balance()
            shift.save(update_fields=['expected_balance'])
            messages.success(request, f'Recorded {m_type.replace("_", " ").title()} of {business.currency_symbol}{amount}.')

    return redirect('sales:shift_detail', shift_id=shift.id)


@login_required
@business_required
def shift_close(request, shift_id):
    business = request.business
    shift = get_object_or_404(CashierShift.objects.for_business(business), id=shift_id)

    if shift.status == 'closed':
        messages.info(request, 'This shift is already closed.')
        return redirect('sales:shift_detail', shift_id=shift.id)

    if request.method == 'POST':
        try:
            closing_balance = Decimal(str(request.POST.get('closing_balance', '0.00'))).quantize(Decimal('0.01'))
            if closing_balance < 0:
                raise ValueError('Closing balance cannot be negative.')
        except Exception:
            messages.error(request, 'Invalid closing balance amount.')
            return redirect('sales:shift_detail', shift_id=shift.id)

        with transaction.atomic():
            expected = shift.recalculate_expected_balance()
            shift.closing_balance = closing_balance
            shift.discrepancy = (closing_balance - expected).quantize(Decimal('0.01'))
            shift.status = 'closed'
            shift.closed_at = timezone.now()
            shift.closed_by = request.user
            notes = request.POST.get('notes', '').strip()
            if notes:
                shift.notes = f"{shift.notes}\nClosing Note: {notes}".strip()
            shift.save()

            CashDrawerMovement.objects.create(
                business=business,
                shift=shift,
                movement_type='closing',
                amount=closing_balance,
                reason=f'Shift Closed (Expected: {expected}, Discrepancy: {shift.discrepancy})',
                created_by=request.user
            )
            messages.success(request, f'Shift closed & reconciled. Discrepancy: {business.currency_symbol}{shift.discrepancy}.')

    return redirect('sales:shift_detail', shift_id=shift.id)
