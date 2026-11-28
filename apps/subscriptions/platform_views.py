from functools import wraps
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.db.models import Sum, Count, Q
from apps.businesses.models import Business, BusinessMembership
from apps.accounts.models import User
from .models import Plan, Subscription, SubscriptionInvoice
from .services import get_or_create_default_plans

def platform_admin_required(view_func):
    """Ensures caller has platform-level super admin authorization."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not (request.user.is_platform_admin or request.user.is_superuser):
            raise PermissionDenied("Platform Super Admin privileges are required to access this resource.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


@platform_admin_required
def platform_dashboard(request):
    """Platform-wide executive SaaS overview."""
    get_or_create_default_plans()

    total_businesses = Business.objects.count()
    active_businesses = Business.objects.filter(is_active=True).count()
    suspended_businesses = Business.objects.filter(is_active=False).count()
    
    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    
    total_subscriptions = Subscription.objects.count()
    active_subscriptions = Subscription.objects.filter(status='active').count()
    trial_subscriptions = Subscription.objects.filter(status='trialing').count()

    # Calculate Monthly Recurring Revenue (MRR) based on active paid subscriptions
    mrr_query = Subscription.objects.filter(status__in=['active', 'trialing'])
    estimated_mrr = 0.0
    for sub in mrr_query:
        if sub.plan:
            estimated_mrr += float(sub.plan.price_monthly)

    total_invoiced_revenue = SubscriptionInvoice.objects.filter(status='paid').aggregate(
        total=Sum('amount')
    )['total'] or 0.00

    recent_businesses = Business.objects.select_related().order_by('-created_at')[:10]
    recent_users = User.objects.order_by('-created_at')[:10]

    return render(request, 'subscriptions/platform/dashboard.html', {
        'total_businesses': total_businesses,
        'active_businesses': active_businesses,
        'suspended_businesses': suspended_businesses,
        'total_users': total_users,
        'active_users': active_users,
        'total_subscriptions': total_subscriptions,
        'active_subscriptions': active_subscriptions,
        'trial_subscriptions': trial_subscriptions,
        'estimated_mrr': round(estimated_mrr, 2),
        'total_invoiced_revenue': total_invoiced_revenue,
        'recent_businesses': recent_businesses,
        'recent_users': recent_users,
    })


@platform_admin_required
def platform_businesses(request):
    """Directory of all business tenants across the SaaS platform."""
    query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    businesses = Business.objects.annotate(
        members_count=Count('memberships', distinct=True)
    ).order_by('-created_at')

    if query:
        businesses = businesses.filter(
            Q(name__icontains=query) | Q(email__icontains=query) | Q(city__icontains=query) | Q(country__icontains=query)
        )

    if status_filter == 'active':
        businesses = businesses.filter(is_active=True)
    elif status_filter == 'suspended':
        businesses = businesses.filter(is_active=False)

    return render(request, 'subscriptions/platform/businesses.html', {
        'businesses': businesses,
        'query': query,
        'status_filter': status_filter,
    })


@platform_admin_required
def platform_toggle_business_status(request, business_id):
    """Toggles business status between active and suspended."""
    business = get_object_or_404(Business, id=business_id)
    if request.method == 'POST':
        business.is_active = not business.is_active
        business.save(update_fields=['is_active'])
        status_label = 'activated' if business.is_active else 'suspended'
        messages.success(request, f"Tenant '{business.name}' has been {status_label}.")
    return redirect('subscriptions:platform_businesses')


@platform_admin_required
def platform_subscriptions(request):
    """Comprehensive list of tenant subscriptions and billing states."""
    subscriptions = Subscription.objects.select_related('business', 'plan').order_by('-created_at')
    invoices = SubscriptionInvoice.objects.select_related('business').order_by('-paid_at')[:20]

    return render(request, 'subscriptions/platform/subscriptions.html', {
        'subscriptions': subscriptions,
        'recent_invoices': invoices,
    })


@platform_admin_required
def platform_plans(request):
    """SaaS plan configuration and tier management."""
    get_or_create_default_plans()
    plans = Plan.objects.annotate(
        subscribers_count=Count('subscriptions')
    ).order_by('sort_order', 'price_monthly')

    return render(request, 'subscriptions/platform/plans.html', {
        'plans': plans,
    })
