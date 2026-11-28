from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F

from apps.accounts.permissions import business_required, role_required
from apps.products.models import Product
from .models import Warehouse, Stock, StockMovement
from .forms import WarehouseForm, StockAdjustmentForm, StockTransferForm

@login_required
@business_required
def inventory_overview(request):
    business = request.business
    warehouse_id = request.GET.get('warehouse')

    stocks = Stock.objects.for_business(business).select_related('product', 'warehouse', 'product__category')
    if warehouse_id:
        stocks = stocks.filter(warehouse_id=warehouse_id)

    paginator = Paginator(stocks, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    warehouses = Warehouse.objects.for_business(business).filter(is_active=True)

    return render(request, 'inventory/overview.html', {
        'page_obj': page_obj,
        'warehouses': warehouses,
        'selected_warehouse': warehouse_id,
        'page_title': 'Inventory & Stock Levels — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def stock_adjust(request):
    business = request.business
    if request.method == 'POST':
        form = StockAdjustmentForm(request.POST, business=business)
        if form.is_valid():
            wh = form.cleaned_data['warehouse']
            product = form.cleaned_data['product']
            adj_type = form.cleaned_data['adjustment_type']
            qty = form.cleaned_data['quantity']
            reason = form.cleaned_data['reason']

            with transaction.atomic():
                stock, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=wh, product=product,
                    defaults={'quantity': 0}
                )

                if adj_type == 'adjustment_add':
                    stock.quantity += qty
                    delta = qty
                else:
                    if not business.allow_negative_stock and stock.quantity < qty:
                        messages.error(request, f'Insufficient stock in {wh.name}. Available: {stock.quantity}')
                        return render(request, 'inventory/adjust.html', {'form': form})
                    stock.quantity -= qty
                    delta = -qty

                stock.save()

                StockMovement.objects.create(
                    business=business,
                    warehouse=wh,
                    product=product,
                    movement_type=adj_type,
                    quantity_change=delta,
                    balance_after=stock.quantity,
                    notes=reason,
                    created_by=request.user
                )

                messages.success(request, f'Stock adjustment recorded for {product.name}. New quantity: {stock.quantity}')
                return redirect('inventory:overview')
    else:
        form = StockAdjustmentForm(business=business)

    return render(request, 'inventory/adjust.html', {
        'form': form,
        'page_title': 'Stock Adjustment — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def stock_transfer(request):
    business = request.business
    if request.method == 'POST':
        form = StockTransferForm(request.POST, business=business)
        if form.is_valid():
            from_wh = form.cleaned_data['from_warehouse']
            to_wh = form.cleaned_data['to_warehouse']
            product = form.cleaned_data['product']
            qty = form.cleaned_data['quantity']
            notes = form.cleaned_data.get('notes', '')

            with transaction.atomic():
                from_stock, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=from_wh, product=product,
                    defaults={'quantity': 0}
                )

                if not business.allow_negative_stock and from_stock.quantity < qty:
                    messages.error(request, f'Source warehouse "{from_wh.name}" only has {from_stock.quantity} in stock.')
                    return render(request, 'inventory/transfer.html', {'form': form})

                to_stock, _ = Stock.objects.select_for_update().get_or_create(
                    business=business, warehouse=to_wh, product=product,
                    defaults={'quantity': 0}
                )

                from_stock.quantity -= qty
                from_stock.save()

                to_stock.quantity += qty
                to_stock.save()

                # Record paired movements
                StockMovement.objects.create(
                    business=business,
                    warehouse=from_wh,
                    product=product,
                    movement_type='transfer_out',
                    quantity_change=-qty,
                    balance_after=from_stock.quantity,
                    notes=f'Transfer to {to_wh.name}. {notes}',
                    created_by=request.user
                )

                StockMovement.objects.create(
                    business=business,
                    warehouse=to_wh,
                    product=product,
                    movement_type='transfer_in',
                    quantity_change=qty,
                    balance_after=to_stock.quantity,
                    notes=f'Transfer from {from_wh.name}. {notes}',
                    created_by=request.user
                )

                messages.success(request, f'Transferred {qty} units of {product.name} from {from_wh.name} to {to_wh.name}.')
                return redirect('inventory:overview')
    else:
        form = StockTransferForm(business=business)

    return render(request, 'inventory/transfer.html', {
        'form': form,
        'page_title': 'Inter-Warehouse Stock Transfer — TRADECORE'
    })

@login_required
@business_required
def warehouse_list(request):
    business = request.business
    if request.method == 'POST':
        form = WarehouseForm(request.POST)
        if form.is_valid():
            wh = form.save(commit=False)
            wh.business = business
            if wh.is_primary:
                Warehouse.objects.for_business(business).update(is_primary=False)
            wh.save()
            messages.success(request, f'Warehouse "{wh.name}" registered.')
            return redirect('inventory:warehouses')
    else:
        form = WarehouseForm()

    warehouses = Warehouse.objects.for_business(business)
    return render(request, 'inventory/warehouses.html', {
        'warehouses': warehouses,
        'form': form,
        'page_title': 'Warehouses & Locations — TRADECORE'
    })

@login_required
@business_required
def movement_history(request):
    business = request.business
    movements = StockMovement.objects.for_business(business).select_related('warehouse', 'product', 'created_by')
    
    paginator = Paginator(movements, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'inventory/movements.html', {
        'page_obj': page_obj,
        'page_title': 'Stock Movement Audit Ledger — TRADECORE'
    })
