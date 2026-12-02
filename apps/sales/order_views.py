from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.utils import timezone

from apps.accounts.permissions import business_required, role_required
from apps.customers.models import Customer
from apps.inventory.models import Warehouse, Stock, StockReservation, StockMovement
from apps.products.models import Product
from .models import (
    Quotation, QuotationItem, SalesOrder, SalesOrderItem,
    DeliveryChallan, CreditNote, Sale, SaleItem
)


@login_required
@business_required
def quotation_list(request):
    business = request.business
    if request.method == 'POST':
        customer = get_object_or_404(Customer.objects.for_business(business), id=request.POST.get('customer'))
        warehouse = get_object_or_404(Warehouse.objects.for_business(business), id=request.POST.get('warehouse'))
        product = get_object_or_404(Product.objects.for_business(business), id=request.POST.get('product'))
        qty = Decimal(request.POST.get('quantity', '1') or '1')
        unit_price = Decimal(request.POST.get('unit_price', product.selling_price) or product.selling_price)
        valid_until = request.POST.get('valid_until') or None

        with transaction.atomic():
            cnt = Quotation.objects.for_business(business).count() + 1001
            total = (qty * unit_price).quantize(Decimal('0.01'))
            q = Quotation.objects.create(
                business=business, quotation_number=f"QT-{cnt}",
                customer=customer, warehouse=warehouse, valid_until=valid_until,
                subtotal=total, total_amount=total, notes=request.POST.get('notes', ''),
                created_by=request.user
            )
            QuotationItem.objects.create(
                quotation=q, product=product, quantity=qty, unit_price=unit_price, total_amount=total
            )
            messages.success(request, f'Quotation {q.quotation_number} created.')
            return redirect('sales:quotations')

    quotations = Quotation.objects.for_business(business).select_related('customer', 'warehouse').prefetch_related('items__product')[:50]
    return render(request, 'sales/quotations.html', {
        'quotations': quotations,
        'customers': Customer.objects.for_business(business).filter(is_active=True),
        'warehouses': Warehouse.objects.for_business(business).filter(is_active=True),
        'products': Product.objects.for_business(business).filter(is_active=True),
        'page_title': 'Sales Quotations — TRADECORE'
    })


@login_required
@business_required
def quotation_convert_to_order(request, quotation_id):
    if request.method == 'POST':
        business = request.business
        q = get_object_or_404(Quotation.objects.for_business(business), id=quotation_id)
        if q.status != 'converted':
            with transaction.atomic():
                cnt = SalesOrder.objects.for_business(business).count() + 1001
                so = SalesOrder.objects.create(
                    business=business, order_number=f"SO-{cnt}", quotation=q,
                    customer=q.customer, warehouse=q.warehouse, status='confirmed',
                    total_amount=q.total_amount, notes=q.notes, created_by=request.user
                )
                for item in q.items.all():
                    SalesOrderItem.objects.create(
                        sales_order=so, product=item.product, quantity=item.quantity,
                        unit_price=item.unit_price, total_amount=item.total_amount
                    )
                    stock, _ = Stock.objects.select_for_update().get_or_create(
                        business=business, warehouse=q.warehouse, product=item.product,
                        defaults={'quantity': Decimal('0.00')}
                    )
                    stock.reserved_quantity += item.quantity
                    stock.save(update_fields=['reserved_quantity'])
                    StockReservation.objects.create(
                        business=business, warehouse=q.warehouse, product=item.product,
                        quantity=item.quantity, reference_type='sales_order',
                        reference_id=so.order_number, created_by=request.user
                    )
                q.status = 'converted'
                q.save(update_fields=['status'])
                messages.success(request, f'Quotation {q.quotation_number} converted to Sales Order {so.order_number} with stock reserved.')
    return redirect('sales:orders')


@login_required
@business_required
def sales_order_list(request):
    business = request.business
    orders = SalesOrder.objects.for_business(business).select_related('customer', 'warehouse', 'quotation').prefetch_related('items__product')[:50]
    return render(request, 'sales/orders.html', {
        'orders': orders,
        'page_title': 'Sales Orders — TRADECORE'
    })


@login_required
@business_required
def sales_order_create_challan(request, order_id):
    if request.method == 'POST':
        business = request.business
        so = get_object_or_404(SalesOrder.objects.for_business(business), id=order_id)
        with transaction.atomic():
            cnt = DeliveryChallan.objects.for_business(business).count() + 1001
            ch = DeliveryChallan.objects.create(
                business=business, challan_number=f"DC-{cnt}", sales_order=so,
                customer=so.customer, warehouse=so.warehouse,
                delivery_address=so.customer.address or '',
                vehicle_number=request.POST.get('vehicle_number', ''),
                status='dispatched', dispatched_at=timezone.now(), created_by=request.user
            )
            so.status = 'dispatched'
            so.save(update_fields=['status'])
            messages.success(request, f'Delivery Challan {ch.challan_number} dispatched.')
    return redirect('sales:challans')


@login_required
@business_required
def challan_list(request):
    business = request.business
    challans = DeliveryChallan.objects.for_business(business).select_related('customer', 'warehouse', 'sales_order')[:50]
    return render(request, 'sales/challans.html', {
        'challans': challans,
        'page_title': 'Delivery Challans — TRADECORE'
    })


@login_required
@business_required
def credit_note_list(request):
    business = request.business
    if request.method == 'POST':
        customer = get_object_or_404(Customer.objects.for_business(business), id=request.POST.get('customer'))
        amount = Decimal(request.POST.get('amount', '0') or '0').quantize(Decimal('0.01'))
        reason = request.POST.get('reason', '').strip()
        if amount > 0:
            with transaction.atomic():
                cnt = CreditNote.objects.for_business(business).count() + 1001
                cn = CreditNote.objects.create(
                    business=business, credit_note_number=f"CN-{cnt}",
                    customer=customer, amount=amount, reason=reason,
                    status='applied', created_by=request.user
                )
                customer.current_balance = max(Decimal('0.00'), customer.current_balance - amount)
                customer.save(update_fields=['current_balance'])
                messages.success(request, f'Credit Note {cn.credit_note_number} issued and applied to customer balance.')
                return redirect('sales:credit_notes')

    credit_notes = CreditNote.objects.for_business(business).select_related('customer', 'sale')[:50]
    return render(request, 'sales/credit_notes.html', {
        'credit_notes': credit_notes,
        'customers': Customer.objects.for_business(business).filter(is_active=True),
        'page_title': 'Customer Credit Notes — TRADECORE'
    })
