import json
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.permissions import business_required, role_required
from apps.products.models import Product, Category
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.customers.models import Customer
from apps.finance.models import Account, FinancialTransaction
from .models import (
    CashierShift, CashDrawerMovement, ParkedOrder,
    Sale, SaleItem, SalePayment, SaleReturn, SaleReturnItem
)


def _user_has_approval_role(request):
    if request.user.is_superuser or getattr(request.user, 'is_platform_admin', False):
        return True
    membership = getattr(request, 'membership', None)
    if not membership:
        return False
    return membership.is_owner or membership.role in ('owner', 'admin', 'manager')


def _process_single_checkout(business, user, payload, has_approval_role):
    """Core atomic POS checkout processor with idempotency, split payments, credit limit & shift integration."""
    items = payload.get('items', [])
    if not items:
        raise ValueError('Cart is empty')

    idempotency_key = (payload.get('idempotency_key') or '').strip() or None
    warehouse_id = payload.get('warehouse_id')
    warehouse = Warehouse.objects.for_business(business).get(id=warehouse_id)

    customer_id = payload.get('customer_id')
    customer = Customer.objects.for_business(business).filter(id=customer_id).first() if customer_id else None

    discount_amount = Decimal(str(payload.get('discount_amount', 0) or 0)).quantize(Decimal('0.01'))
    shipping_amount = Decimal(str(payload.get('shipping_amount', 0) or 0)).quantize(Decimal('0.01'))
    if discount_amount < 0 or shipping_amount < 0:
        raise ValueError('Discount and shipping cannot be negative.')

    # Support split payments list OR legacy single payment_method + paid_amount
    raw_payments = payload.get('payments')
    payments_to_create = []
    if isinstance(raw_payments, list) and len(raw_payments) > 0:
        for p in raw_payments:
            amt = Decimal(str(p.get('amount', 0) or 0)).quantize(Decimal('0.01'))
            if amt > 0:
                payments_to_create.append({
                    'payment_method': p.get('payment_method', 'cash'),
                    'amount': amt,
                    'reference_number': p.get('reference_number', ''),
                })
        paid_amount = sum((p['amount'] for p in payments_to_create), Decimal('0.00'))
    else:
        paid_amount = Decimal(str(payload.get('paid_amount', 0) or 0)).quantize(Decimal('0.01'))
        if paid_amount > 0:
            payments_to_create.append({
                'payment_method': payload.get('payment_method', 'cash'),
                'amount': paid_amount,
                'reference_number': payload.get('payment_reference', ''),
            })

    with transaction.atomic():
        # Duplicate transaction prevention via idempotency_key
        if idempotency_key:
            existing_sale = Sale.objects.select_for_update().filter(
                business=business, idempotency_key=idempotency_key
            ).first()
            if existing_sale:
                return existing_sale, True

        # Active shift resolution
        active_shift = CashierShift.objects.select_for_update().filter(
            business=business, cashier=user, status='open'
        ).first() or CashierShift.objects.select_for_update().filter(
            business=business, status='open'
        ).first()

        subtotal = Decimal('0.00')
        tax_total = Decimal('0.00')

        invoice_num = f"{business.invoice_prefix}{business.next_invoice_number}"
        business.next_invoice_number += 1
        business.save(update_fields=['next_invoice_number'])

        sale = Sale.objects.create(
            business=business,
            invoice_number=invoice_num,
            idempotency_key=idempotency_key,
            customer=customer,
            warehouse=warehouse,
            shift=active_shift,
            subtotal=subtotal,
            tax_amount=tax_total,
            discount_amount=discount_amount,
            shipping_amount=shipping_amount,
            total_amount=Decimal('0.00'),
            paid_amount=paid_amount,
            notes=payload.get('notes', ''),
            created_by=user
        )

        for item_data in items:
            product_id = item_data['product_id']
            qty = Decimal(str(item_data['quantity']))
            if qty <= 0:
                raise ValueError('Item quantity must be greater than zero.')

            product = Product.objects.for_business(business).get(id=product_id)
            unit_price = Decimal(str(item_data.get('unit_price', product.selling_price))).quantize(Decimal('0.01'))

            line_subtotal = (qty * unit_price).quantize(Decimal('0.01'))
            tax_rate = product.tax_rate
            line_tax = ((line_subtotal * tax_rate) / Decimal('100.00')).quantize(Decimal('0.01'))
            line_total = line_subtotal + line_tax

            subtotal += line_subtotal
            tax_total += line_tax

            SaleItem.objects.create(
                sale=sale,
                product=product,
                quantity=qty,
                unit_price=unit_price,
                tax_rate=tax_rate,
                tax_amount=line_tax,
                total_amount=line_total
            )

            stock, _ = Stock.objects.select_for_update().get_or_create(
                business=business,
                warehouse=warehouse,
                product=product,
                defaults={'quantity': Decimal('0.00')}
            )

            if not business.allow_negative_stock and stock.quantity < qty:
                raise ValueError(f"Insufficient stock for {product.name} (Available: {stock.quantity}, Requested: {qty})")

            stock.quantity -= qty
            stock.save()

            StockMovement.objects.create(
                business=business,
                warehouse=warehouse,
                product=product,
                movement_type='sale',
                quantity_change=-qty,
                balance_after=stock.quantity,
                reference_id=invoice_num,
                notes=f"POS Sale #{invoice_num}",
                created_by=user
            )

        # Discount approval permission check (>10% requires manager/admin/owner)
        if discount_amount > Decimal('0.00'):
            max_staff_discount = (subtotal * Decimal('0.10')).quantize(Decimal('0.01'))
            if discount_amount > max_staff_discount and not has_approval_role:
                raise ValueError(
                    f"Discount ({discount_amount}) exceeds 10% staff limit ({max_staff_discount}). Manager or Owner approval required."
                )
            sale.discount_approved_by = user

        total_amount = max(Decimal('0.00'), (subtotal + tax_total + shipping_amount - discount_amount).quantize(Decimal('0.01')))
        sale.subtotal = subtotal
        sale.tax_amount = tax_total
        sale.total_amount = total_amount

        if paid_amount >= total_amount:
            sale.payment_status = 'paid'
        elif paid_amount > Decimal('0.00'):
            sale.payment_status = 'partial'
        else:
            sale.payment_status = 'unpaid'

        # Customer credit limit validation
        unpaid_due = max(Decimal('0.00'), total_amount - paid_amount)
        if unpaid_due > Decimal('0.00') and customer:
            if customer.credit_limit > Decimal('0.00') and (customer.current_balance + unpaid_due) > customer.credit_limit:
                raise ValueError(
                    f"Customer credit limit exceeded! Limit: {customer.credit_limit}, Current Balance: {customer.current_balance}, New Due: {unpaid_due}"
                )
            customer.current_balance += unpaid_due
            customer.save(update_fields=['current_balance'])

        sale.save()

        # Record split/single payments & update cash shift + double-entry ledger
        cash_collected = Decimal('0.00')
        for p in payments_to_create:
            SalePayment.objects.create(
                sale=sale,
                payment_method=p['payment_method'],
                amount=p['amount'],
                reference_number=p['reference_number'],
                created_by=user
            )
            if p['payment_method'] == 'cash':
                cash_collected += p['amount']

        if paid_amount > Decimal('0.00'):
            asset_acc = Account.objects.for_business(business).filter(
                account_type='asset', is_active=True
            ).first()
            if not asset_acc:
                asset_acc = Account.objects.create(
                    business=business,
                    code='1010',
                    name='Cash On Hand',
                    account_type='asset',
                    opening_balance=Decimal('0.00'),
                    current_balance=Decimal('0.00')
                )
            asset_acc.current_balance += paid_amount
            asset_acc.save(update_fields=['current_balance'])

            methods_label = ', '.join(sorted({p['payment_method'].upper() for p in payments_to_create}))
            FinancialTransaction.objects.create(
                business=business,
                reference_number=f"POS-TXN-{sale.invoice_number}",
                transaction_type='income',
                to_account=asset_acc,
                amount=paid_amount,
                description=f"POS Sale Settlement #{sale.invoice_number} ({methods_label})",
                created_by=user
            )

        if active_shift and cash_collected > Decimal('0.00'):
            CashDrawerMovement.objects.create(
                business=business,
                shift=active_shift,
                movement_type='sale_cash',
                amount=cash_collected,
                reason=f"POS Sale #{sale.invoice_number}",
                created_by=user
            )
            active_shift.recalculate_expected_balance()
            active_shift.save(update_fields=['expected_balance'])

        # Remove parked order if resuming one
        parked_id = payload.get('parked_order_id')
        if parked_id:
            ParkedOrder.objects.for_business(business).filter(id=parked_id).delete()

        return sale, False


@login_required
@business_required
def pos_terminal(request):
    business = request.business
    warehouses = Warehouse.objects.for_business(business).filter(is_active=True)
    customers = Customer.objects.for_business(business).filter(is_active=True)
    categories = Category.objects.for_business(business).filter(is_active=True)
    default_warehouse = warehouses.filter(is_primary=True).first() or warehouses.first()

    active_shift = CashierShift.objects.for_business(business).filter(
        cashier=request.user, status='open'
    ).select_related('register').first() or CashierShift.objects.for_business(business).filter(
        status='open'
    ).select_related('register').first()

    parked_orders = ParkedOrder.objects.for_business(business).select_related('customer', 'warehouse')[:20]

    return render(request, 'sales/pos.html', {
        'warehouses': warehouses,
        'customers': customers,
        'categories': categories,
        'default_warehouse': default_warehouse,
        'active_shift': active_shift,
        'parked_orders': parked_orders,
        'can_approve_discount': _user_has_approval_role(request),
        'page_title': 'Point of Sale (POS) — TRADECORE'
    })


@login_required
@business_required
def pos_product_search(request):
    business = request.business
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category')
    warehouse_id = request.GET.get('warehouse')

    products = Product.objects.for_business(business).filter(is_active=True).select_related('category', 'unit')
    if query:
        products = products.filter(Q(name__icontains=query) | Q(sku__icontains=query) | Q(barcode__icontains=query))
    if category_id:
        products = products.filter(category_id=category_id)

    products_list = list(products[:30])

    stock_map = {}
    if warehouse_id and products_list:
        warehouse = Warehouse.objects.for_business(business).filter(id=warehouse_id).first()
        if warehouse:
            stocks = Stock.objects.for_business(business).filter(
                warehouse=warehouse, product__in=products_list
            )
            stock_map = {s.product_id: float(s.quantity) for s in stocks}

    data = []
    for p in products_list:
        data.append({
            'id': str(p.id),
            'name': p.name,
            'sku': p.sku,
            'barcode': p.barcode or '',
            'price': float(p.selling_price),
            'tax_rate': float(p.tax_rate),
            'stock': stock_map.get(p.id, 0.0),
            'image': p.image.url if p.image else None,
        })

    return JsonResponse({'products': data})


@login_required
@business_required
def pos_checkout(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)

    try:
        payload = json.loads(request.body)
        sale, duplicate = _process_single_checkout(
            request.business, request.user, payload, _user_has_approval_role(request)
        )
        return JsonResponse({
            'success': True,
            'duplicate_prevented': duplicate,
            'invoice_id': str(sale.id),
            'invoice_number': sale.invoice_number,
            'total_amount': float(sale.total_amount),
            'paid_amount': float(sale.paid_amount),
            'redirect_url': f'/app/sales/{sale.id}/',
            'receipt_url': f'/app/sales/{sale.id}/receipt/'
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@business_required
def pos_park_order(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)

    business = request.business
    try:
        payload = json.loads(request.body)
        items = payload.get('items', [])
        if not items:
            return JsonResponse({'error': 'Cannot park an empty cart.'}, status=400)

        warehouse = Warehouse.objects.for_business(business).get(id=payload.get('warehouse_id'))
        customer_id = payload.get('customer_id')
        customer = Customer.objects.for_business(business).filter(id=customer_id).first() if customer_id else None
        discount_amount = Decimal(str(payload.get('discount_amount', 0) or 0)).quantize(Decimal('0.01'))
        label = (payload.get('reference_label') or '').strip() or (customer.name if customer else 'Walk-in Hold')

        parked = ParkedOrder.objects.create(
            business=business,
            warehouse=warehouse,
            customer=customer,
            reference_label=label,
            items_json=items,
            discount_amount=discount_amount,
            notes=payload.get('notes', ''),
            parked_by=request.user
        )
        return JsonResponse({
            'success': True,
            'parked_id': str(parked.id),
            'reference_label': parked.reference_label,
        })
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@business_required
def pos_parked_list(request):
    orders = ParkedOrder.objects.for_business(request.business).select_related('customer', 'warehouse')[:20]
    data = [{
        'id': str(o.id),
        'reference_label': o.reference_label,
        'customer_id': str(o.customer.id) if o.customer else '',
        'customer_name': o.customer.name if o.customer else 'Walk-in Customer',
        'warehouse_id': str(o.warehouse.id),
        'items': o.items_json,
        'discount_amount': float(o.discount_amount),
        'created_at': o.created_at.strftime('%b %d, %H:%M'),
    } for o in orders]
    return JsonResponse({'parked_orders': data})


@login_required
@business_required
def pos_delete_parked(request, parked_id):
    if request.method == 'POST':
        ParkedOrder.objects.for_business(request.business).filter(id=parked_id).delete()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'POST required'}, status=400)


@login_required
@business_required
def pos_sync_offline(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=400)

    try:
        payload = json.loads(request.body)
        orders = payload.get('orders', [])
        results = []
        has_approval = _user_has_approval_role(request)

        for idx, order_payload in enumerate(orders):
            try:
                sale, duplicate = _process_single_checkout(
                    request.business, request.user, order_payload, has_approval
                )
                results.append({
                    'index': idx,
                    'success': True,
                    'duplicate_prevented': duplicate,
                    'invoice_number': sale.invoice_number,
                    'idempotency_key': order_payload.get('idempotency_key'),
                })
            except Exception as err:
                results.append({
                    'index': idx,
                    'success': False,
                    'error': str(err),
                    'idempotency_key': order_payload.get('idempotency_key'),
                })

        return JsonResponse({'success': True, 'results': results})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


@login_required
@business_required
def sale_list(request):
    business = request.business
    sales = Sale.objects.for_business(business).select_related('customer', 'warehouse', 'created_by', 'shift')
    pending_returns = SaleReturn.objects.for_business(business).filter(status='pending').select_related('sale', 'created_by')

    paginator = Paginator(sales, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'sales/list.html', {
        'page_obj': page_obj,
        'pending_returns': pending_returns,
        'can_approve_returns': _user_has_approval_role(request),
        'page_title': 'Sales & Invoices — TRADECORE'
    })


@login_required
@business_required
def sale_detail(request, sale_id):
    business = request.business
    sale = get_object_or_404(
        Sale.objects.for_business(business).select_related('customer', 'warehouse', 'created_by', 'shift'),
        id=sale_id
    )
    items = sale.items.select_related('product')
    payments = sale.payments.all()

    return render(request, 'sales/detail.html', {
        'sale': sale,
        'items': items,
        'payments': payments,
        'page_title': f'Invoice #{sale.invoice_number} — TRADECORE'
    })


@login_required
@business_required
def sale_thermal_receipt(request, sale_id):
    business = request.business
    sale = get_object_or_404(
        Sale.objects.for_business(business).select_related('customer', 'warehouse', 'created_by', 'shift__register'),
        id=sale_id
    )
    width = request.GET.get('width', '80mm')
    if width not in ('58mm', '80mm'):
        width = '80mm'

    return render(request, 'sales/receipt_thermal.html', {
        'sale': sale,
        'items': sale.items.select_related('product'),
        'payments': sale.payments.all(),
        'receipt_width': width,
        'page_title': f'Receipt #{sale.invoice_number} ({width})'
    })


def _finalize_sale_return(business, sale_return, approver):
    """Execute stock restocking, cash drawer refund, and customer balance reconciliation."""
    sale = sale_return.sale
    if sale_return.restock_inventory:
        for item in sale.items.all():
            stock, _ = Stock.objects.select_for_update().get_or_create(
                business=business, warehouse=sale.warehouse, product=item.product,
                defaults={'quantity': Decimal('0.00')}
            )
            stock.quantity += item.quantity
            stock.save()

            StockMovement.objects.create(
                business=business,
                warehouse=sale.warehouse,
                product=item.product,
                movement_type='sale_return',
                quantity_change=item.quantity,
                balance_after=stock.quantity,
                reference_id=sale_return.return_number,
                notes=f"Customer return: {sale_return.reason}",
                created_by=approver
            )

    if sale.customer and sale.due_amount > 0:
        sale.customer.current_balance = max(Decimal('0.00'), sale.customer.current_balance - sale.due_amount)
        sale.customer.save(update_fields=['current_balance'])

    if sale_return.refund_amount > 0:
        open_shift = CashierShift.objects.for_business(business).filter(status='open').first()
        if open_shift:
            CashDrawerMovement.objects.create(
                business=business,
                shift=open_shift,
                movement_type='refund_cash',
                amount=sale_return.refund_amount,
                reason=f"Refund {sale_return.return_number} for #{sale.invoice_number}",
                created_by=approver
            )
            open_shift.recalculate_expected_balance()
            open_shift.save(update_fields=['expected_balance'])

    sale.status = 'refunded'
    sale.save(update_fields=['status'])

    sale_return.status = 'approved'
    sale_return.approved_by = approver
    sale_return.approved_at = timezone.now()
    sale_return.save(update_fields=['status', 'approved_by', 'approved_at'])


@login_required
@business_required
def sale_return_view(request, sale_id):
    business = request.business
    sale = get_object_or_404(Sale.objects.for_business(business), id=sale_id)

    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        restock = request.POST.get('restock') == 'on'
        can_approve = _user_has_approval_role(request)

        with transaction.atomic():
            return_num = f"RET-{sale.invoice_number}"
            sale_return = SaleReturn.objects.create(
                business=business,
                sale=sale,
                return_number=return_num,
                status='approved' if can_approve else 'pending',
                refund_amount=sale.paid_amount,
                restock_inventory=restock,
                reason=reason,
                created_by=request.user
            )

            if can_approve:
                _finalize_sale_return(business, sale_return, request.user)
                messages.success(request, f'Return {return_num} approved and processed. Stock and balances reconciled.')
            else:
                messages.info(request, f'Return request {return_num} submitted and pending Manager/Owner approval.')

            return redirect('sales:detail', sale_id=sale.id)

    return render(request, 'sales/return.html', {
        'sale': sale,
        'can_approve': _user_has_approval_role(request),
        'page_title': f'Process Return for #{sale.invoice_number}'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'manager')
def sale_return_approve(request, return_id):
    if request.method == 'POST':
        business = request.business
        sale_return = get_object_or_404(SaleReturn.objects.for_business(business), id=return_id)
        if sale_return.status == 'pending':
            with transaction.atomic():
                _finalize_sale_return(business, sale_return, request.user)
            messages.success(request, f'Return {sale_return.return_number} approved and processed.')
    return redirect('sales:list')


@login_required
@business_required
@role_required('owner', 'admin', 'manager')
def sale_return_reject(request, return_id):
    if request.method == 'POST':
        business = request.business
        sale_return = get_object_or_404(SaleReturn.objects.for_business(business), id=return_id)
        if sale_return.status == 'pending':
            sale_return.status = 'rejected'
            sale_return.approved_by = request.user
            sale_return.approved_at = timezone.now()
            sale_return.save(update_fields=['status', 'approved_by', 'approved_at'])
            messages.warning(request, f'Return request {sale_return.return_number} rejected.')
    return redirect('sales:list')
