from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone

from apps.accounts.permissions import business_required, role_required
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.products.models import Product
from apps.suppliers.models import Supplier
from .models import (
    Purchase, PurchaseItem, PurchaseRequisition, PurchaseRequisitionItem,
    GoodsReceivedNote, GRNItem, SupplierReturn, SupplierReturnItem, DebitNote
)


@login_required
@business_required
def requisition_list(request):
    business = request.business
    if request.method == 'POST':
        wh = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('warehouse'))
        prod = get_object_or_404(Product.objects.for_business(business), id=request.POST.get('product'))
        qty = Decimal(request.POST.get('quantity', '1') or '1')
        est_cost = Decimal(request.POST.get('estimated_cost', prod.purchase_price) or prod.purchase_price)
        with transaction.atomic():
            cnt = PurchaseRequisition.objects.for_business(business).count() + 1001
            pr = PurchaseRequisition.objects.create(
                business=business, requisition_number=f"PR-{cnt}",
                warehouse=wh, notes=request.POST.get('notes', ''), requested_by=request.user
            )
            PurchaseRequisitionItem.objects.create(
                requisition=pr, product=prod, quantity=qty, estimated_cost=est_cost
            )
            messages.success(request, f'Purchase Requisition {pr.requisition_number} submitted.')
            return redirect('purchases:requisitions')

    requisitions = PurchaseRequisition.objects.for_business(business).select_related('warehouse', 'requested_by', 'approved_by').prefetch_related('items__product')[:50]
    return render(request, 'purchases/requisitions.html', {
        'requisitions': requisitions,
        'warehouses': Warehouse.objects.for_business(business).filter(is_active=True),
        'products': Product.objects.for_business(business).filter(is_active=True),
        'page_title': 'Purchase Requisitions — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'manager')
def requisition_approve(request, req_id):
    if request.method == 'POST':
        pr = get_object_or_404(PurchaseRequisition.objects.for_business(request.business), id=req_id)
        if pr.status == 'pending':
            pr.status = 'approved'
            pr.approved_by = request.user
            pr.save(update_fields=['status', 'approved_by'])
            messages.success(request, f'Requisition {pr.requisition_number} approved.')
    return redirect('purchases:requisitions')


@login_required
@business_required
def grn_list(request):
    business = request.business
    if request.method == 'POST':
        po = get_object_or_404(Purchase.objects.for_business(business), id=request.POST.get('purchase'))
        item = po.items.first()
        if item:
            qty_recv = Decimal(request.POST.get('quantity_received', '0') or '0')
            if qty_recv > 0:
                with transaction.atomic():
                    cnt = GoodsReceivedNote.objects.for_business(business).count() + 1001
                    grn = GoodsReceivedNote.objects.create(
                        business=business, grn_number=f"GRN-{cnt}",
                        purchase=po, warehouse=po.warehouse,
                        notes=request.POST.get('notes', ''), received_by=request.user
                    )
                    GRNItem.objects.create(
                        grn=grn, product=item.product,
                        quantity_ordered=item.quantity, quantity_received=qty_recv
                    )
                    item.received_quantity += qty_recv
                    item.save(update_fields=['received_quantity'])

                    stock, _ = Stock.objects.select_for_update().get_or_create(
                        business=business, warehouse=po.warehouse, product=item.product,
                        defaults={'quantity': Decimal('0.00')}
                    )
                    stock.quantity += qty_recv
                    stock.save()
                    StockMovement.objects.create(
                        business=business, warehouse=po.warehouse, product=item.product,
                        movement_type='purchase', quantity_change=qty_recv,
                        balance_after=stock.quantity, reference_id=grn.grn_number,
                        notes=f"GRN against {po.purchase_number}", created_by=request.user
                    )
                    if item.received_quantity >= item.quantity:
                        po.status = 'received'
                    else:
                        po.status = 'partial'
                    po.save(update_fields=['status'])
                    messages.success(request, f'GRN {grn.grn_number} recorded ({qty_recv} units received).')
                    return redirect('purchases:grns')

    grns = GoodsReceivedNote.objects.for_business(business).select_related('purchase', 'warehouse', 'received_by').prefetch_related('items__product')[:50]
    purchases = Purchase.objects.for_business(business).select_related('supplier')[:50]
    return render(request, 'purchases/grns.html', {
        'grns': grns,
        'purchases': purchases,
        'page_title': 'Goods Received Notes (GRN) — TRADECORE'
    })


@login_required
@business_required
def debit_note_list(request):
    business = request.business
    if request.method == 'POST':
        supplier = get_object_or_404(Supplier.objects.for_business(business), id=request.POST.get('supplier'))
        amount = Decimal(request.POST.get('amount', '0') or '0').quantize(Decimal('0.01'))
        reason = request.POST.get('reason', '').strip()
        if amount > 0:
            with transaction.atomic():
                cnt = DebitNote.objects.for_business(business).count() + 1001
                dn = DebitNote.objects.create(
                    business=business, debit_note_number=f"DN-{cnt}",
                    supplier=supplier, amount=amount, reason=reason,
                    status='settled', created_by=request.user
                )
                supplier.current_balance = max(Decimal('0.00'), supplier.current_balance - amount)
                supplier.save(update_fields=['current_balance'])
                messages.success(request, f'Debit Note {dn.debit_note_number} issued and settled against supplier balance.')
                return redirect('purchases:debit_notes')

    debit_notes = DebitNote.objects.for_business(business).select_related('supplier', 'purchase')[:50]
    return render(request, 'purchases/debit_notes.html', {
        'debit_notes': debit_notes,
        'suppliers': Supplier.objects.for_business(business).filter(is_active=True),
        'page_title': 'Supplier Debit Notes — TRADECORE'
    })
