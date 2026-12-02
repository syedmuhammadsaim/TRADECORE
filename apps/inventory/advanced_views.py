from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from datetime import timedelta

from apps.accounts.permissions import business_required, role_required
from apps.products.models import Product
from .models import (
    Warehouse, Stock, StockMovement, ProductBatch, SerialNumber,
    StockReservation, StockTransferRequest, StockCount, StockCountItem
)


@login_required
@business_required
def batch_list(request):
    business = request.business
    if request.method == 'POST':
        wh = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('warehouse'))
        prod = get_object_or_404(Product.objects.for_business(business), id=request.POST.get('product'))
        batch_no = request.POST.get('batch_number', '').strip()
        lot_no = request.POST.get('lot_number', '').strip()
        exp = request.POST.get('expiry_date') or None
        qty = Decimal(request.POST.get('quantity', '0') or '0')
        cost = Decimal(request.POST.get('unit_cost', '0') or '0')

        if batch_no and qty > 0:
            with transaction.atomic():
                ProductBatch.objects.create(
                    business=business, warehouse=wh, product=prod,
                    batch_number=batch_no, lot_number=lot_no,
                    expiry_date=exp, quantity=qty, unit_cost=cost
                )
                stock, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=wh, product=prod, defaults={'quantity': Decimal('0.00')}
                )
                stock.quantity += qty
                stock.save()
                StockMovement.objects.create(
                    business=business, warehouse=wh, product=prod,
                    movement_type='opening', quantity_change=qty,
                    balance_after=stock.quantity, reference_id=f"BATCH-{batch_no}",
                    notes=f"Batch {batch_no} added", created_by=request.user
                )
            messages.success(request, f'Batch {batch_no} recorded and stock updated.')
            return redirect('inventory:batches')

    batches = ProductBatch.objects.for_business(business).select_related('product', 'warehouse')
    filter_mode = request.GET.get('filter', '')
    today = timezone.now().date()
    if filter_mode == 'expired':
        batches = batches.filter(expiry_date__lt=today, quantity__gt=0)
    elif filter_mode == 'expiring':
        batches = batches.filter(expiry_date__gte=today, expiry_date__lte=today + timedelta(days=30), quantity__gt=0)

    return render(request, 'inventory/batches.html', {
        'batches': batches,
        'warehouses': Warehouse.objects.for_business(business).filter(is_active=True),
        'products': Product.objects.for_business(business).filter(is_active=True),
        'filter_mode': filter_mode,
        'page_title': 'Batches, Lots & Expiry Tracking — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def batch_writeoff(request, batch_id):
    if request.method == 'POST':
        business = request.business
        batch = get_object_or_404(ProductBatch.objects.for_business(business), id=batch_id)
        if batch.quantity > 0:
            with transaction.atomic():
                qty = batch.quantity
                stock = Stock.objects.select_for_update().filter(
                    business=business, warehouse=batch.warehouse, product=batch.product
                ).first()
                if stock:
                    stock.quantity = max(Decimal('0.00'), stock.quantity - qty)
                    stock.save()
                    StockMovement.objects.create(
                        business=business, warehouse=batch.warehouse, product=batch.product,
                        movement_type='expired_writeoff', quantity_change=-qty,
                        balance_after=stock.quantity, reference_id=f"WO-{batch.batch_number}",
                        notes=f"Expired/Damaged write-off for batch {batch.batch_number}",
                        created_by=request.user
                    )
                batch.quantity = Decimal('0.00')
                batch.is_damaged = True
                batch.is_active = False
                batch.save()
                messages.warning(request, f'Batch {batch.batch_number} written off from inventory.')
    return redirect('inventory:batches')


@login_required
@business_required
def serial_list(request):
    business = request.business
    if request.method == 'POST':
        prod = get_object_or_404(Product.objects.for_business(business), id=request.POST.get('product'))
        wh = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('warehouse'))
        sn = request.POST.get('serial_number', '').strip()
        if sn:
            if SerialNumber.objects.for_business(business).filter(serial_number=sn).exists():
                messages.error(request, f'Serial number "{sn}" already exists.')
            else:
                SerialNumber.objects.create(business=business, product=prod, warehouse=wh, serial_number=sn)
                messages.success(request, f'Serial number "{sn}" registered.')
                return redirect('inventory:serials')

    serials = SerialNumber.objects.for_business(business).select_related('product', 'warehouse', 'sale')[:100]
    return render(request, 'inventory/serials.html', {
        'serials': serials,
        'warehouses': Warehouse.objects.for_business(business).filter(is_active=True),
        'products': Product.objects.for_business(business).filter(is_active=True),
        'page_title': 'Serial Number Tracking — TRADECORE'
    })


@login_required
@business_required
def stock_count_list(request):
    business = request.business
    if request.method == 'POST':
        wh = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('warehouse'))
        prod = get_object_or_404(Product.objects.for_business(business), id=request.POST.get('product'))
        counted_qty = Decimal(request.POST.get('counted_quantity', '0') or '0')
        notes = request.POST.get('notes', '').strip()

        with transaction.atomic():
            stock, _ = Stock.objects.select_for_update().get_or_create(
                business=business, warehouse=wh, product=prod, defaults={'quantity': Decimal('0.00')}
            )
            cnt = StockCount.objects.for_business(business).count() + 101
            sc = StockCount.objects.create(
                business=business, count_number=f"CNT-{cnt}", warehouse=wh,
                status='reconciled', notes=notes,
                created_by=request.user, reconciled_by=request.user, reconciled_at=timezone.now()
            )
            variance = counted_qty - stock.quantity
            StockCountItem.objects.create(
                stock_count=sc, product=prod, system_quantity=stock.quantity,
                counted_quantity=counted_qty, variance=variance
            )
            if variance != 0:
                stock.quantity = counted_qty
                stock.save()
                StockMovement.objects.create(
                    business=business, warehouse=wh, product=prod,
                    movement_type='adjustment_add' if variance > 0 else 'adjustment_sub',
                    quantity_change=variance, balance_after=stock.quantity,
                    reference_id=sc.count_number,
                    notes=f"Physical Stock Count Reconciliation ({sc.count_number})",
                    created_by=request.user
                )
            messages.success(request, f'Physical count {sc.count_number} reconciled (Variance: {variance}).')
            return redirect('inventory:counts')

    counts = StockCount.objects.for_business(business).select_related('warehouse', 'reconciled_by').prefetch_related('items__product')[:30]
    return render(request, 'inventory/counts.html', {
        'counts': counts,
        'warehouses': Warehouse.objects.for_business(business).filter(is_active=True),
        'products': Product.objects.for_business(business).filter(is_active=True),
        'page_title': 'Physical Stock Counting & Reconciliation — TRADECORE'
    })


@login_required
@business_required
def reorder_suggestions(request):
    business = request.business
    low_stocks = Stock.objects.for_business(business).filter(
        quantity__lte=F('min_stock_level')
    ).select_related('product', 'warehouse')

    suggestions = []
    for s in low_stocks:
        suggested_qty = max(Decimal('1.00'), s.max_stock_level - s.quantity)
        suggestions.append({
            'stock': s,
            'suggested_qty': suggested_qty,
            'estimated_cost': suggested_qty * s.product.purchase_price,
        })

    return render(request, 'inventory/reorders.html', {
        'suggestions': suggestions,
        'page_title': 'Automatic Reorder Suggestions — TRADECORE'
    })


@login_required
@business_required
def transfer_approval_list(request):
    business = request.business
    if request.method == 'POST':
        from_wh = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('from_warehouse'))
        to_wh = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('to_warehouse'))
        prod = get_object_or_404(Product.objects.for_business(business), id=request.POST.get('product'))
        qty = Decimal(request.POST.get('quantity', '0') or '0')
        if from_wh == to_wh:
            messages.error(request, 'Source and destination warehouses must be different.')
        elif qty > 0:
            cnt = StockTransferRequest.objects.for_business(business).count() + 101
            StockTransferRequest.objects.create(
                business=business, transfer_number=f"TRF-{cnt}",
                from_warehouse=from_wh, to_warehouse=to_wh, product=prod,
                quantity=qty, notes=request.POST.get('notes', ''), requested_by=request.user
            )
            messages.success(request, f'Transfer request TRF-{cnt} submitted for approval.')
            return redirect('inventory:transfer_approvals')

    transfers = StockTransferRequest.objects.for_business(business).select_related(
        'from_warehouse', 'to_warehouse', 'product', 'requested_by', 'approved_by'
    )[:50]
    return render(request, 'inventory/transfer_approvals.html', {
        'transfers': transfers,
        'warehouses': Warehouse.objects.for_business(business).filter(is_active=True),
        'products': Product.objects.for_business(business).filter(is_active=True),
        'page_title': 'Stock Transfer Approvals — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def transfer_approve(request, transfer_id):
    if request.method == 'POST':
        business = request.business
        trf = get_object_or_404(StockTransferRequest.objects.for_business(business), id=transfer_id)
        if trf.status == 'pending':
            with transaction.atomic():
                src, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=trf.from_warehouse, product=trf.product,
                    defaults={'quantity': Decimal('0.00')}
                )
                if not business.allow_negative_stock and src.quantity < trf.quantity:
                    messages.error(request, f'Insufficient stock in {trf.from_warehouse.name} to approve {trf.transfer_number}.')
                    return redirect('inventory:transfer_approvals')

                dst, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=trf.to_warehouse, product=trf.product,
                    defaults={'quantity': Decimal('0.00')}
                )
                src.quantity -= trf.quantity
                src.save()
                dst.quantity += trf.quantity
                dst.save()

                StockMovement.objects.create(
                    business=business, warehouse=trf.from_warehouse, product=trf.product,
                    movement_type='transfer_out', quantity_change=-trf.quantity,
                    balance_after=src.quantity, reference_id=trf.transfer_number,
                    notes=f"Approved transfer to {trf.to_warehouse.name}", created_by=request.user
                )
                StockMovement.objects.create(
                    business=business, warehouse=trf.to_warehouse, product=trf.product,
                    movement_type='transfer_in', quantity_change=trf.quantity,
                    balance_after=dst.quantity, reference_id=trf.transfer_number,
                    notes=f"Approved transfer from {trf.from_warehouse.name}", created_by=request.user
                )
                trf.status = 'approved'
                trf.approved_by = request.user
                trf.approved_at = timezone.now()
                trf.save()
                messages.success(request, f'Transfer {trf.transfer_number} approved and stock moved.')
    return redirect('inventory:transfer_approvals')
