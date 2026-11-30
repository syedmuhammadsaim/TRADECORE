from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction

from apps.accounts.permissions import business_required, role_required
from apps.suppliers.models import Supplier
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.products.models import Product
from .models import Purchase, PurchaseItem, PurchasePayment

@login_required
@business_required
def purchase_list(request):
    business = request.business
    purchases = Purchase.objects.for_business(business).select_related('supplier', 'warehouse', 'created_by')

    paginator = Paginator(purchases, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'purchases/list.html', {
        'page_obj': page_obj,
        'page_title': 'Purchases & Procurement — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def purchase_create(request):
    business = request.business
    suppliers = Supplier.objects.for_business(business).filter(is_active=True)
    warehouses = Warehouse.objects.for_business(business).filter(is_active=True)
    products = Product.objects.for_business(business).filter(is_active=True)

    if request.method == 'POST':
        supplier_id = request.POST.get('supplier')
        warehouse_id = request.POST.get('warehouse')
        paid_amount = Decimal(request.POST.get('paid_amount', '0.00') or '0.00')
        payment_method = request.POST.get('payment_method', 'bank_transfer')
        notes = request.POST.get('notes', '')

        product_ids = request.POST.getlist('product_id[]')
        quantities = request.POST.getlist('quantity[]')
        unit_costs = request.POST.getlist('unit_cost[]')

        if not product_ids:
            messages.error(request, 'Please add at least one product item to the purchase order.')
            return render(request, 'purchases/form.html', {
                'suppliers': suppliers,
                'warehouses': warehouses,
                'products': products,
            })

        supplier = get_object_or_404(Supplier.objects.for_business(business), id=supplier_id)
        warehouse = get_object_or_404(Warehouse.objects.for_business(business), id=warehouse_id)

        with transaction.atomic():
            purchase_count = Purchase.objects.for_business(business).count() + 1
            po_number = f"PO-{purchase_count:05d}"

            purchase = Purchase.objects.create(
                business=business,
                purchase_number=po_number,
                supplier=supplier,
                warehouse=warehouse,
                status='received',
                subtotal=Decimal('0.00'),
                total_amount=Decimal('0.00'),
                paid_amount=paid_amount,
                notes=notes,
                created_by=request.user
            )

            subtotal = Decimal('0.00')

            for p_id, qty_str, cost_str in zip(product_ids, quantities, unit_costs):
                product = Product.objects.for_business(business).get(id=p_id)
                qty = Decimal(qty_str)
                unit_cost = Decimal(cost_str)
                line_total = qty * unit_cost
                subtotal += line_total

                PurchaseItem.objects.create(
                    purchase=purchase,
                    product=product,
                    quantity=qty,
                    unit_cost=unit_cost,
                    total_amount=line_total
                )

                # Inventory Receiving (Auto stock addition)
                stock, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=warehouse, product=product,
                    defaults={'quantity': Decimal('0.00')}
                )
                stock.quantity += qty
                stock.save()

                StockMovement.objects.create(
                    business=business,
                    warehouse=warehouse,
                    product=product,
                    movement_type='purchase',
                    quantity_change=qty,
                    balance_after=stock.quantity,
                    reference_id=po_number,
                    notes=f"Goods received from {supplier.company_name}",
                    created_by=request.user
                )

            purchase.subtotal = subtotal
            purchase.total_amount = subtotal

            if paid_amount >= subtotal:
                purchase.payment_status = 'paid'
            elif paid_amount > 0:
                purchase.payment_status = 'partial'
            else:
                purchase.payment_status = 'unpaid'

            purchase.save()

            if paid_amount > 0:
                from apps.finance.models import Account, FinancialTransaction
                PurchasePayment.objects.create(
                    purchase=purchase,
                    payment_method=payment_method,
                    amount=paid_amount,
                    created_by=request.user
                )

                # Double-entry ledger integration: Deduct from paying asset account
                asset_acc = Account.objects.for_business(business).filter(
                    account_type='asset', is_active=True
                ).first()
                if asset_acc:
                    asset_acc.current_balance -= paid_amount
                    asset_acc.save(update_fields=['current_balance'])

                    FinancialTransaction.objects.create(
                        business=business,
                        reference_number=f"PO-TXN-{purchase.purchase_number}",
                        transaction_type='expense',
                        from_account=asset_acc,
                        amount=paid_amount,
                        description=f"Procurement Payment for PO #{purchase.purchase_number} to {supplier.company_name}",
                        created_by=request.user
                    )

            # Update supplier payable balance for any unpaid dues
            unpaid_due = subtotal - paid_amount
            if unpaid_due > 0:
                supplier.current_balance += unpaid_due
                supplier.save(update_fields=['current_balance'])

            messages.success(request, f'Purchase Order {po_number} recorded and inventory received into {warehouse.name}.')
            return redirect('purchases:detail', purchase_id=purchase.id)

    return render(request, 'purchases/form.html', {
        'suppliers': suppliers,
        'warehouses': warehouses,
        'products': products,
        'page_title': 'Create Purchase Order & Receive Stock — TRADECORE'
    })

@login_required
@business_required
def purchase_detail(request, purchase_id):
    business = request.business
    purchase = get_object_or_404(
        Purchase.objects.for_business(business).select_related('supplier', 'warehouse', 'created_by'),
        id=purchase_id
    )
    items = purchase.items.select_related('product')
    payments = purchase.payments.all()

    return render(request, 'purchases/detail.html', {
        'purchase': purchase,
        'items': items,
        'payments': payments,
        'page_title': f'Purchase #{purchase.purchase_number} — TRADECORE'
    })
