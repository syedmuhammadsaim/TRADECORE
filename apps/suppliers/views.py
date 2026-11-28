from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q

from apps.accounts.permissions import business_required, role_required
from .models import Supplier
from .forms import SupplierForm

@login_required
@business_required
def supplier_list(request):
    business = request.business
    query = request.GET.get('q', '').strip()

    suppliers = Supplier.objects.for_business(business).filter(is_active=True)
    if query:
        suppliers = suppliers.filter(Q(company_name__icontains=query) | Q(contact_person__icontains=query) | Q(phone__icontains=query))

    paginator = Paginator(suppliers, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'suppliers/list.html', {
        'page_obj': page_obj,
        'query': query,
        'page_title': 'Suppliers & Vendors — TRADECORE'
    })

@login_required
@business_required
def supplier_create(request):
    business = request.business
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supp = form.save(commit=False)
            supp.business = business
            supp.current_balance = supp.opening_balance
            supp.save()
            messages.success(request, f'Supplier "{supp.company_name}" added.')
            return redirect('suppliers:list')
    else:
        form = SupplierForm()

    return render(request, 'suppliers/form.html', {
        'form': form,
        'page_title': 'Add New Supplier — TRADECORE'
    })

@login_required
@business_required
def supplier_edit(request, supplier_id):
    business = request.business
    supplier = get_object_or_404(Supplier.objects.for_business(business), id=supplier_id)

    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, f'Supplier "{supplier.company_name}" updated.')
            return redirect('suppliers:list')
    else:
        form = SupplierForm(instance=supplier)

    return render(request, 'suppliers/form.html', {
        'form': form,
        'supplier': supplier,
        'page_title': f'Edit Supplier — {supplier.company_name}'
    })

@login_required
@business_required
def supplier_detail(request, supplier_id):
    business = request.business
    supplier = get_object_or_404(Supplier.objects.for_business(business), id=supplier_id)

    return render(request, 'suppliers/detail.html', {
        'supplier': supplier,
        'page_title': f'Supplier Profile — {supplier.company_name}'
    })
