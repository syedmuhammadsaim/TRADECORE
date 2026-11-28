from datetime import timedelta
from django.utils import timezone
from django.db import transaction
from .models import Plan, Subscription, SubscriptionInvoice
from apps.businesses.models import BusinessMembership
from apps.products.models import Product
from apps.branches.models import Branch
from apps.inventory.models import Warehouse

def get_or_create_default_plans():
    """Seeds default standard plans if they do not exist."""
    plans_data = [
        {
            'name': 'Starter Free',
            'slug': 'free',
            'description': 'Essential toolkit for sole proprietors, freelancers, and small single-store startups.',
            'price_monthly': 0.00,
            'price_yearly': 0.00,
            'max_users': 2,
            'max_branches': 1,
            'max_warehouses': 1,
            'max_products': 50,
            'features': ['Single Branch / Store', 'Standard Point of Sale', 'Basic Inventory', '50 Products Max', 'Standard Reports'],
            'is_popular': False,
            'sort_order': 1,
        },
        {
            'name': 'Growth Pro',
            'slug': 'growth-pro',
            'description': 'High-performance suite for growing retail, distribution, and commercial trade businesses.',
            'price_monthly': 49.00,
            'price_yearly': 490.00,
            'max_users': 10,
            'max_branches': 3,
            'max_warehouses': 3,
            'max_products': 2000,
            'features': ['Up to 3 Branches', 'Multi-Warehouse Inventory', 'Full Financial Accounting', '2,000 Products Catalog', 'Excel & PDF Reports', 'Priority Support'],
            'is_popular': True,
            'sort_order': 2,
        },
        {
            'name': 'Enterprise Scale',
            'slug': 'enterprise-scale',
            'description': 'Unlimited power, dedicated isolation, and enterprise controls for large multi-branch chains.',
            'price_monthly': 149.00,
            'price_yearly': 1490.00,
            'max_users': -1,
            'max_branches': -1,
            'max_warehouses': -1,
            'max_products': -1,
            'features': ['Unlimited Users & Employees', 'Unlimited Branches & Locations', 'Unlimited Warehouses', 'Unlimited Products & SKUs', 'Custom Export Pipelines', '24/7 Dedicated Account Manager'],
            'is_popular': False,
            'sort_order': 3,
        },
    ]

    created_plans = []
    for p in plans_data:
        plan, _ = Plan.objects.get_or_create(
            slug=p['slug'],
            defaults=p
        )
        created_plans.append(plan)
    return created_plans


def get_business_subscription(business):
    """Retrieves business subscription or establishes a 14-day trial of Growth Pro or Free Plan."""
    if hasattr(business, 'subscription'):
        return business.subscription
    
    get_or_create_default_plans()
    default_plan = Plan.objects.filter(slug='growth-pro').first() or Plan.objects.first()
    
    now = timezone.now()
    trial_ends = now + timedelta(days=14)
    
    subscription = Subscription.objects.create(
        business=business,
        plan=default_plan,
        status='trialing',
        billing_cycle='monthly',
        start_date=now,
        end_date=trial_ends,
        trial_ends_at=trial_ends,
        auto_renew=True
    )
    return subscription


def get_usage_summary(business):
    """
    Computes exact usage counters and compares against current active subscription plan limits.
    """
    subscription = get_business_subscription(business)
    plan = subscription.plan

    # Compute live counts
    users_count = BusinessMembership.objects.filter(business=business, is_active=True).count()
    products_count = Product.objects.filter(business=business, is_active=True).count()
    branches_count = Branch.objects.filter(business=business, is_active=True).count()
    warehouses_count = Warehouse.objects.filter(business=business, is_active=True).count()

    def calc_stat(current, limit):
        if limit == -1:
            return {
                'current': current,
                'limit': 'Unlimited',
                'limit_raw': -1,
                'percent': 0,
                'allowed': True,
                'remaining': 'Unlimited'
            }
        percent = min(100, int((current / limit) * 100)) if limit > 0 else 100
        allowed = current < limit
        remaining = max(0, limit - current)
        return {
            'current': current,
            'limit': limit,
            'limit_raw': limit,
            'percent': percent,
            'allowed': allowed,
            'remaining': remaining
        }

    return {
        'subscription': subscription,
        'plan': plan,
        'users': calc_stat(users_count, plan.max_users),
        'products': calc_stat(products_count, plan.max_products),
        'branches': calc_stat(branches_count, plan.max_branches),
        'warehouses': calc_stat(warehouses_count, plan.max_warehouses),
    }


def check_plan_limit(business, limit_type):
    """
    Returns True if business is within limits for the specified limit_type ('users', 'products', 'branches', 'warehouses').
    """
    usage = get_usage_summary(business)
    stat = usage.get(limit_type)
    if not stat:
        return True
    return stat['allowed']


@transaction.atomic
def change_business_plan(business, plan, billing_cycle='monthly', payment_method='Credit Card'):
    """
    Upgrades or changes subscription plan for a tenant and generates an invoice record.
    """
    subscription = get_business_subscription(business)
    now = timezone.now()
    
    if billing_cycle == 'yearly':
        duration_days = 365
        amount = plan.price_yearly
    else:
        duration_days = 30
        amount = plan.price_monthly

    end_date = now + timedelta(days=duration_days)

    subscription.plan = plan
    subscription.status = 'active'
    subscription.billing_cycle = billing_cycle
    subscription.start_date = now
    subscription.end_date = end_date
    subscription.auto_renew = True
    subscription.save()

    # Create Invoice record
    inv_number = f"SUB-{business.id.hex[:6].upper()}-{now.strftime('%Y%m%d%H%M')}"
    invoice = SubscriptionInvoice.objects.create(
        business=business,
        subscription=subscription,
        plan_name=plan.name,
        invoice_number=inv_number,
        amount=amount,
        billing_cycle=billing_cycle,
        status='paid',
        payment_method=payment_method,
        paid_at=now
    )

    return subscription, invoice
