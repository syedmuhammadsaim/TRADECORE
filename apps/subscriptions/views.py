from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from apps.accounts.permissions import role_required, business_required
from .models import Plan, SubscriptionInvoice
from .services import get_business_subscription, get_usage_summary, change_business_plan, get_or_create_default_plans

@login_required
@business_required
def my_subscription(request):
    """Business subscription overview and quota usage meter."""
    business = request.business
    usage = get_usage_summary(business)
    recent_invoices = SubscriptionInvoice.objects.filter(business=business)[:10]

    return render(request, 'subscriptions/my_subscription.html', {
        'business': business,
        'usage': usage,
        'subscription': usage['subscription'],
        'plan': usage['plan'],
        'recent_invoices': recent_invoices,
    })


@login_required
@business_required
def plans_list(request):
    """Displays available plans comparison table for self-service tier selection."""
    get_or_create_default_plans()
    plans = Plan.objects.filter(is_active=True).order_by('sort_order', 'price_monthly')
    current_subscription = get_business_subscription(request.business)

    return render(request, 'subscriptions/plans.html', {
        'business': request.business,
        'plans': plans,
        'current_subscription': current_subscription,
    })


@login_required
@business_required
@role_required('owner', 'admin')
def select_plan(request, plan_id):
    """Allows business owner/admin to choose and switch subscription plan."""
    plan = get_object_or_404(Plan, id=plan_id, is_active=True)
    billing_cycle = request.POST.get('billing_cycle', 'monthly')
    payment_method = request.POST.get('payment_method', 'Credit Card')

    if request.method == 'POST':
        subscription, invoice = change_business_plan(
            business=request.business,
            plan=plan,
            billing_cycle=billing_cycle,
            payment_method=payment_method
        )
        messages.success(request, f"Successfully activated plan '{plan.name}'! Invoice {invoice.invoice_number} generated.")
        return redirect('subscriptions:my_subscription')

    current_subscription = get_business_subscription(request.business)
    return render(request, 'subscriptions/confirm_plan.html', {
        'business': request.business,
        'plan': plan,
        'current_subscription': current_subscription,
    })
