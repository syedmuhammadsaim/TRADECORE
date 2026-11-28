from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q

from apps.accounts.permissions import business_required, role_required
from .models import Customer
from .forms import CustomerForm

@login_required
@business_required
def customer_list(request):
    business = request.business
    query = request.GET.get('q', '').strip()

    customers = Customer.objects.for_business(business).filter(is_active=True)
    if query:
        customers = customers.filter(Q(name__icontains=query) | Q(phone__icontains=query) | Q(email__icontains=query))

    paginator = Paginator(customers, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'customers/list.html', {
        'page_obj': page_obj,
        'query': query,
        'page_title': 'Customers & CRM — TRADECORE'
    })

@login_required
@business_required
def customer_create(request):
    business = request.business
    if request.method == 'POST':
        form = CustomerForm(request.POST)
        if form.is_valid():
            cust = form.save(commit=False)
            cust.business = business
            cust.current_balance = cust.opening_balance
            cust.save()
            messages.success(request, f'Customer "{cust.name}" registered.')
            return redirect('customers:list')
    else:
        form = CustomerForm()

    return render(request, 'customers/form.html', {
        'form': form,
        'page_title': 'Add New Customer — TRADECORE'
    })

@login_required
@business_required
def customer_edit(request, customer_id):
    business = request.business
    customer = get_object_or_404(Customer.objects.for_business(business), id=customer_id)

    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, f'Customer "{customer.name}" updated.')
            return redirect('customers:list')
    else:
        form = CustomerForm(instance=customer)

    return render(request, 'customers/form.html', {
        'form': form,
        'customer': customer,
        'page_title': f'Edit Customer — {customer.name}'
    })

@login_required
@business_required
def customer_detail(request, customer_id):
    business = request.business
    customer = get_object_or_404(Customer.objects.for_business(business), id=customer_id)

    return render(request, 'customers/detail.html', {
        'customer': customer,
        'page_title': f'Customer Profile — {customer.name}'
    })
