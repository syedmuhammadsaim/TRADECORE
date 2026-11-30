import json
from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse, HttpResponse
from django.db import transaction
from django.db.models import Q, F

from apps.accounts.permissions import business_required, role_required
from apps.products.models import Product, Category
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.customers.models import Customer
from .models import Sale, SaleItem, SalePayment, SaleReturn, SaleReturnItem

@login_required
@business_required
def pos_terminal(request):
    business = request.business
    warehouses = Warehouse.objects.for_business(business).filter(is_active=True)
    customers = Customer.objects.for_business(business).filter(is_active=True)
    categories = Category.objects.for_business(business).filter(is_active=True)

    default_warehouse = warehouses.filter(is_primary=True).first() or warehouses.first()

    return render(request, 'sales/pos.html', {
        'warehouses': warehouses,
        'customers': customers,
        'categories': categories,
        'default_warehouse': default_warehouse,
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
    
    # Optimized batch stock query (Eliminates N+1 query loop)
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

    business = request.business

    try:
        payload = json.loads(request.body)
        items = payload.get('items', [])
        if not items:
            return JsonResponse({'error': 'Cart is empty'}, status=400)

        warehouse_id = payload.get('warehouse_id')
        warehouse = Warehouse.objects.for_business(business).get(id=warehouse_id)

        customer_id = payload.get('customer_id')
        customer = Customer.objects.for_business(business).filter(id=customer_id).first() if customer_id else None

        payment_method = payload.get('payment_method', 'cash')
        paid_amount = Decimal(str(payload.get('paid_amount', 0)))
        discount_amount = Decimal(str(payload.get('discount_amount', 0)))
        shipping_amount = Decimal(str(payload.get('shipping_amount', 0)))

        with transaction.atomic():
            subtotal = Decimal('0.00')
            tax_total = Decimal('0.00')

            # Build invoice number
            invoice_num = f"{business.invoice_prefix}{business.next_invoice_number}"
            business.next_invoice_number += 1
            business.save(update_fields=['next_invoice_number'])

            sale = Sale.objects.create(
                business=business,
                invoice_number=invoice_num,
                customer=customer,
                warehouse=warehouse,
                subtotal=subtotal,
                tax_amount=tax_total,
                discount_amount=discount_amount,
                shipping_amount=shipping_amount,
                total_amount=Decimal('0.00'),
                paid_amount=paid_amount,
                created_by=request.user
            )

            for item_data in items:
                product_id = item_data['product_id']
                qty = Decimal(str(item_data['quantity']))
                product = Product.objects.for_business(business).get(id=product_id)
                unit_price = Decimal(str(item_data.get('unit_price', product.selling_price)))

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

                # Stock verification & decrement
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
                    created_by=request.user
                )

            total_amount = max(Decimal('0.00'), (subtotal + tax_total + shipping_amount - discount_amount).quantize(Decimal('0.01')))
            sale.subtotal = subtotal
            sale.tax_amount = tax_total
            sale.total_amount = total_amount

            # Payment status evaluation
            if paid_amount >= total_amount:
                sale.payment_status = 'paid'
            elif paid_amount > Decimal('0.00'):
                sale.payment_status = 'partial'
            else:
                sale.payment_status = 'unpaid'

            sale.save()

            if paid_amount > Decimal('0.00'):
                from apps.finance.models import Account, FinancialTransaction
                SalePayment.objects.create(
                    sale=sale,
                    payment_method=payment_method,
                    amount=paid_amount,
                    reference_number=payload.get('payment_reference', ''),
                    created_by=request.user
                )

                # Double-entry ledger integration: Settle into primary asset account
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

                FinancialTransaction.objects.create(
                    business=business,
                    reference_number=f"POS-TXN-{sale.invoice_number}",
                    transaction_type='income',
                    to_account=asset_acc,
                    amount=paid_amount,
                    description=f"POS Sale Settlement #{sale.invoice_number} ({payment_method.upper()})",
                    created_by=request.user
                )

            # Customer ledger update for outstanding receivables
            unpaid_due = total_amount - paid_amount
            if customer and unpaid_due > 0:
                customer.current_balance += unpaid_due
                customer.save(update_fields=['current_balance'])

            return JsonResponse({
                'success': True,
                'invoice_id': str(sale.id),
                'invoice_number': sale.invoice_number,
                'total_amount': float(sale.total_amount),
                'paid_amount': float(sale.paid_amount),
                'redirect_url': f'/app/sales/{sale.id}/'
            })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)

@login_required
@business_required
def sale_list(request):
    business = request.business
    sales = Sale.objects.for_business(business).select_related('customer', 'warehouse', 'created_by')

    paginator = Paginator(sales, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'sales/list.html', {
        'page_obj': page_obj,
        'page_title': 'Sales & Invoices — TRADECORE'
    })

@login_required
@business_required
def sale_detail(request, sale_id):
    business = request.business
    sale = get_object_or_404(Sale.objects.for_business(business).select_related('customer', 'warehouse', 'created_by'), id=sale_id)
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
@role_required('owner', 'admin', 'manager')
def sale_return_view(request, sale_id):
    business = request.business
    sale = get_object_or_404(Sale.objects.for_business(business), id=sale_id)

    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        restock = request.POST.get('restock') == 'on'

        with transaction.atomic():
            return_num = f"RET-{sale.invoice_number}"
            sale_return = SaleReturn.objects.create(
                business=business,
                sale=sale,
                return_number=return_num,
                refund_amount=sale.paid_amount,
                restock_inventory=restock,
                reason=reason,
                created_by=request.user
            )

            if restock:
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
                        reference_id=return_num,
                        notes=f"Customer return: {reason}",
                        created_by=request.user
                    )

            # If customer owed money on this sale, adjust balance
            if sale.customer and sale.due_amount > 0:
                sale.customer.current_balance = max(Decimal('0.00'), sale.customer.current_balance - sale.due_amount)
                sale.customer.save(update_fields=['current_balance'])

            sale.status = 'refunded'
            sale.save(update_fields=['status'])

            messages.success(request, f'Return {return_num} processed. Stock and balances reconciled.')
            return redirect('sales:detail', sale_id=sale.id)

    return render(request, 'sales/return.html', {
        'sale': sale,
        'page_title': f'Process Return for #{sale.invoice_number}'
    })
