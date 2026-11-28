from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum

from apps.accounts.permissions import business_required, role_required
from apps.inventory.models import Warehouse, Stock, StockMovement
from .models import Product, Category, Unit
from .forms import ProductForm, CategoryForm, UnitForm

@login_required
@business_required
def product_list(request):
    business = request.business
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category')

    products = Product.objects.for_business(business).filter(is_active=True).select_related('category', 'unit')

    if query:
        products = products.filter(Q(name__icontains=query) | Q(sku__icontains=query) | Q(barcode__icontains=query))
    if category_id:
        products = products.filter(category_id=category_id)

    paginator = Paginator(products, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.for_business(business).filter(is_active=True)

    return render(request, 'products/list.html', {
        'page_obj': page_obj,
        'categories': categories,
        'query': query,
        'category_id': category_id,
        'page_title': 'Products & Catalog — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def product_create(request):
    business = request.business
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, business=business)
        if form.is_valid():
            with transaction.atomic():
                product = form.save(commit=False)
                product.business = business
                product.save()

                initial_stock = form.cleaned_data.get('initial_stock') or 0
                if initial_stock > 0:
                    primary_warehouse = Warehouse.objects.for_business(business).filter(is_primary=True).first()
                    if not primary_warehouse:
                        primary_warehouse = Warehouse.objects.create(
                            business=business,
                            name='Primary Warehouse',
                            code='WH-MAIN',
                            is_primary=True
                        )
                    Stock.objects.create(
                        business=business,
                        warehouse=primary_warehouse,
                        product=product,
                        quantity=initial_stock
                    )
                    StockMovement.objects.create(
                        business=business,
                        warehouse=primary_warehouse,
                        product=product,
                        movement_type='opening',
                        quantity_change=initial_stock,
                        balance_after=initial_stock,
                        notes='Initial opening stock recorded on product creation',
                        created_by=request.user
                    )

                messages.success(request, f'Product "{product.name}" created successfully.')
                return redirect('products:list')
    else:
        form = ProductForm(business=business)

    return render(request, 'products/form.html', {
        'form': form,
        'page_title': 'Add New Product — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin', 'manager', 'inventory_manager')
def product_edit(request, product_id):
    business = request.business
    product = get_object_or_404(Product.objects.for_business(business), id=product_id)

    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product, business=business)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product "{product.name}" updated successfully.')
            return redirect('products:list')
    else:
        form = ProductForm(instance=product, business=business)

    return render(request, 'products/form.html', {
        'form': form,
        'product': product,
        'page_title': f'Edit Product — {product.name}'
    })

@login_required
@business_required
@role_required('owner', 'admin')
def product_delete(request, product_id):
    business = request.business
    product = get_object_or_404(Product.objects.for_business(business), id=product_id)
    product.is_active = False
    product.save(update_fields=['is_active'])
    messages.success(request, f'Product "{product.name}" has been archived.')
    return redirect('products:list')

@login_required
@business_required
def category_list(request):
    business = request.business
    if request.method == 'POST':
        form = CategoryForm(request.POST, business=business)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.business = business
            cat.save()
            messages.success(request, f'Category "{cat.name}" added successfully.')
            return redirect('products:category_list')
    else:
        form = CategoryForm(business=business)

    categories = Category.objects.for_business(business).select_related('parent')
    return render(request, 'products/categories.html', {
        'categories': categories,
        'form': form,
        'page_title': 'Product Categories — TRADECORE'
    })

@login_required
@business_required
def unit_list(request):
    business = request.business
    if request.method == 'POST':
        form = UnitForm(request.POST)
        if form.is_valid():
            unit = form.save(commit=False)
            unit.business = business
            unit.save()
            messages.success(request, f'Unit "{unit.name}" added.')
            return redirect('products:unit_list')
    else:
        form = UnitForm()

    units = Unit.objects.for_business(business)
    return render(request, 'products/units.html', {
        'units': units,
        'form': form,
        'page_title': 'Units of Measure — TRADECORE'
    })
