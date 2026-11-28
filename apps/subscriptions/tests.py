from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.subscriptions.models import Plan, Subscription, SubscriptionInvoice
from apps.subscriptions.services import (
    get_or_create_default_plans,
    get_business_subscription,
    get_usage_summary,
    check_plan_limit,
    change_business_plan
)

class SubscriptionsAndPlatformAdminTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Regular business user
        self.owner = User.objects.create_user(
            email='owner@acme.com',
            password='StrongPassword123!',
            first_name='John',
            last_name='Owner'
        )

        # Platform super admin
        self.platform_admin = User.objects.create_user(
            email='superadmin@tradecore.io',
            password='AdminPassword123!',
            first_name='Super',
            last_name='Admin',
            is_platform_admin=True
        )

        # Create business
        self.business = Business.objects.create(
            name='Acme Enterprise',
            slug='acme-enterprise',
            email='info@acme.com'
        )
        self.membership = BusinessMembership.objects.create(
            user=self.owner,
            business=self.business,
            role='owner',
            is_owner=True
        )

    def test_default_plans_creation(self):
        plans = get_or_create_default_plans()
        self.assertTrue(len(plans) >= 3)
        slugs = [p.slug for p in plans]
        self.assertIn('free', slugs)
        self.assertIn('growth-pro', slugs)
        self.assertIn('enterprise-scale', slugs)

    def test_business_subscription_initialization(self):
        sub = get_business_subscription(self.business)
        self.assertIsNotNone(sub)
        self.assertEqual(sub.business, self.business)
        self.assertTrue(sub.is_valid)
        self.assertEqual(sub.status, 'trialing')

    def test_plan_limits_and_usage(self):
        sub = get_business_subscription(self.business)
        free_plan = Plan.objects.get(slug='free')
        sub.plan = free_plan
        sub.save()

        # Free plan max_products is 50
        usage = get_usage_summary(self.business)
        self.assertEqual(usage['products']['limit_raw'], 50)
        self.assertEqual(usage['products']['current'], 0)
        self.assertTrue(check_plan_limit(self.business, 'products'))

        # Create 50 products
        products = [
            Product(
                business=self.business,
                name=f"SKU Item {i}",
                sku=f"SKU-{i}",
                selling_price=10.00
            ) for i in range(50)
        ]
        Product.objects.bulk_create(products)

        # Now limit should be reached
        usage = get_usage_summary(self.business)
        self.assertEqual(usage['products']['current'], 50)
        self.assertFalse(check_plan_limit(self.business, 'products'))

    def test_plan_upgrade_and_invoice_generation(self):
        get_or_create_default_plans()
        ent_plan = Plan.objects.get(slug='enterprise-scale')
        
        sub, invoice = change_business_plan(
            business=self.business,
            plan=ent_plan,
            billing_cycle='yearly',
            payment_method='Corporate Wire'
        )

        self.assertEqual(sub.plan, ent_plan)
        self.assertEqual(sub.status, 'active')
        self.assertEqual(sub.billing_cycle, 'yearly')
        self.assertIsNotNone(invoice)
        self.assertEqual(invoice.amount, ent_plan.price_yearly)
        self.assertEqual(SubscriptionInvoice.objects.filter(business=self.business).count(), 1)

    def test_platform_admin_views_security(self):
        # 1. Anonymous user redirected to login
        response = self.client.get(reverse('subscriptions:platform_dashboard'))
        self.assertEqual(response.status_code, 302)

        # 2. Regular business owner denied with 403 Forbidden
        self.client.force_login(self.owner)
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()
        
        response = self.client.get(reverse('subscriptions:platform_dashboard'))
        self.assertEqual(response.status_code, 403)

        # 3. Platform Admin allowed access
        self.client.force_login(self.platform_admin)
        response = self.client.get(reverse('subscriptions:platform_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'TRADECORE SaaS Command Centre')

    def test_platform_toggle_business_status(self):
        self.client.force_login(self.platform_admin)
        self.assertTrue(self.business.is_active)

        # Toggle to suspended
        response = self.client.post(
            reverse('subscriptions:platform_toggle_status', kwargs={'business_id': self.business.id}),
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertFalse(self.business.is_active)

        # Toggle back to active
        response = self.client.post(
            reverse('subscriptions:platform_toggle_status', kwargs={'business_id': self.business.id}),
            follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.business.refresh_from_db()
        self.assertTrue(self.business.is_active)
