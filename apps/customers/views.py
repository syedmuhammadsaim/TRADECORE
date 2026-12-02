from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone

from apps.accounts.permissions import business_required
from apps.sales.models import Sale, CreditNote
from .models import Customer, CustomerGroup
from .forms import CustomerForm


@login_required
@business_required
def customer_list(request):
    business = request.business
    query = request.GET.get('q', '').strip()

    customers = Customer.objects.for_business(business).filter(is_active=True).select_related('group')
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
    customer = get_object_or_404(Customer.objects.for_business(business).select_related('group'), id=customer_id)
    sales = Sale.objects.for_business(business).filter(customer=customer).order_by('-sale_date')[:30]
    credit_notes = CreditNote.objects.for_business(business).filter(customer=customer)[:20]

    return render(request, 'customers/detail.html', {
        'customer': customer,
        'sales': sales,
        'credit_notes': credit_notes,
        'page_title': f'Customer Statement — {customer.name}'
    })


@login_required
@business_required
def customer_groups(request):
    business = request.business
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        disc = Decimal(request.POST.get('discount_percentage', '0') or '0')
        if name:
            CustomerGroup.objects.get_or_create(
                business=business, name=name,
                defaults={'discount_percentage': disc, 'description': request.POST.get('description', '')}
            )
            messages.success(request, f'Customer Group "{name}" saved.')
            return redirect('customers:groups')

    groups = CustomerGroup.objects.for_business(business)
    return render(request, 'customers/groups.html', {
        'groups': groups,
        'page_title': 'Customer Groups & Loyalty — TRADECORE'
    })


@login_required
@business_required
def receivable_aging(request):
    business = request.business
    now = timezone.now()
    unpaid_sales = Sale.objects.for_business(business).filter(
        payment_status__in=['partial', 'unpaid'], status='completed', customer__isnull=False
    ).select_related('customer')

    aging_rows = []
    totals = {'0_30': Decimal('0.00'), '31_60': Decimal('0.00'), '61_90': Decimal('0.00'), '90_plus': Decimal('0.00')}
    for s in unpaid_sales:
        due = s.due_amount
        if due <= 0:
            continue
        days = (now - s.sale_date).days
        if days <= 30:
            bucket = '0-30 Days'
            totals['0_30'] += due
        elif days <= 60:
            bucket = '31-60 Days'
            totals['31_60'] += due
        elif days <= 90:
            bucket = '61-90 Days'
            totals['61_90'] += due
        else:
            bucket = '90+ Days'
            totals['90_plus'] += due
        aging_rows.append({'sale': s, 'days': days, 'bucket': bucket, 'due': due})

    return render(request, 'customers/aging.html', {
        'aging_rows': aging_rows,
        'totals': totals,
        'page_title': 'Receivable Aging Report — TRADECORE'
    })
