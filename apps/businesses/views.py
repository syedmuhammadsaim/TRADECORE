from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction

from apps.accounts.permissions import business_required, role_required
from .models import Business, BusinessMembership
from .forms import BusinessOnboardingForm, BusinessSettingsForm

@login_required
def onboarding(request):
    # If user already has an active business, they can still create an additional one
    if request.method == 'POST':
        form = BusinessOnboardingForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                business = form.save()
                membership = BusinessMembership.objects.create(
                    user=request.user,
                    business=business,
                    role='owner',
                    is_owner=True
                )
                request.session['active_business_id'] = str(business.id)
                messages.success(request, f'Business "{business.name}" has been successfully provisioned!')
                return redirect('businesses:dashboard')
    else:
        initial = {
            'email': request.user.email,
            'phone': request.user.phone,
            'country': 'United States',
            'currency': 'USD',
            'currency_symbol': '$',
            'default_tax_rate': 0.00,
            'invoice_prefix': 'INV-',
            'timezone': 'UTC',
        }
        form = BusinessOnboardingForm(initial=initial)

    return render(request, 'businesses/onboarding.html', {
        'form': form,
        'page_title': 'Enterprise Business Onboarding — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin')
def business_settings(request):
    business = request.business
    if request.method == 'POST':
        form = BusinessSettingsForm(request.POST, request.FILES, instance=business)
        if form.is_valid():
            form.save()
            messages.success(request, 'Business configuration updated successfully.')
            return redirect('businesses:settings')
    else:
        form = BusinessSettingsForm(instance=business)

    return render(request, 'businesses/settings.html', {
        'form': form,
        'business': business,
        'page_title': f'{business.name} — Business Settings'
    })

@login_required
def switch_business(request, business_id):
    membership = BusinessMembership.objects.filter(
        user=request.user,
        business_id=business_id,
        is_active=True
    ).select_related('business').first()

    if membership:
        request.session['active_business_id'] = str(membership.business.id)
        messages.success(request, f'Switched active workspace to "{membership.business.name}".')
    else:
        messages.error(request, 'You do not have access to that business workspace.')

    return redirect('businesses:dashboard')

@login_required
def business_list(request):
    memberships = BusinessMembership.objects.filter(
        user=request.user,
        is_active=True
    ).select_related('business')

    return render(request, 'businesses/list.html', {
        'memberships': memberships,
        'page_title': 'My Business Workspaces — TRADECORE'
    })

from django.db.models import Sum, F, Q
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.customers.models import Customer
from apps.suppliers.models import Supplier

@login_required
def dashboard(request):
    if not getattr(request, 'business', None):
        return redirect('businesses:onboarding')

    business = request.business

    # Live Database Metrics
    total_products = Product.objects.for_business(business).filter(is_active=True).count()
    total_customers = Customer.objects.for_business(business).filter(is_active=True).count()
    total_suppliers = Supplier.objects.for_business(business).filter(is_active=True).count()
    total_warehouses = Warehouse.objects.for_business(business).filter(is_active=True).count()

    total_receivables = Customer.objects.for_business(business).filter(current_balance__gt=0).aggregate(
        total=Sum('current_balance')
    )['total'] or 0

    total_payables = Supplier.objects.for_business(business).filter(current_balance__gt=0).aggregate(
        total=Sum('current_balance')
    )['total'] or 0

    low_stock_items = Stock.objects.for_business(business).filter(
        quantity__lte=F('product__alert_quantity')
    ).select_related('product', 'warehouse')[:6]

    recent_movements = StockMovement.objects.for_business(business).select_related(
        'product', 'warehouse', 'created_by'
    )[:6]

    return render(request, 'dashboard/index.html', {
        'page_title': f'{business.name} — Enterprise Dashboard',
        'business': business,
        'total_products': total_products,
        'total_customers': total_customers,
        'total_suppliers': total_suppliers,
        'total_warehouses': total_warehouses,
        'total_receivables': total_receivables,
        'total_payables': total_payables,
        'low_stock_items': low_stock_items,
        'recent_movements': recent_movements,
    })
