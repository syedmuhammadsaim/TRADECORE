from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership

class MultiTenancyAndOnboardingTestCase(TestCase):
    def setUp(self):
        self.client_a = Client()
        self.client_b = Client()

        # Tenant A
        self.user_a = User.objects.create_user(
            email='alice@tenanta.com',
            password='Password123!',
            first_name='Alice',
            last_name='Owner'
        )
        self.business_a = Business.objects.create(
            name='Alpha Retail Corp',
            business_type='retail',
            currency='USD',
            currency_symbol='$'
        )
        self.membership_a = BusinessMembership.objects.create(
            user=self.user_a,
            business=self.business_a,
            role='owner',
            is_owner=True
        )

        # Tenant B
        self.user_b = User.objects.create_user(
            email='bob@tenantb.com',
            password='Password123!',
            first_name='Bob',
            last_name='Owner'
        )
        self.business_b = Business.objects.create(
            name='Beta Wholesale Logistics',
            business_type='wholesale',
            currency='EUR',
            currency_symbol='€'
        )
        self.membership_b = BusinessMembership.objects.create(
            user=self.user_b,
            business=self.business_b,
            role='owner',
            is_owner=True
        )

    def test_onboarding_new_business(self):
        new_user = User.objects.create_user(
            email='carol@newtenant.com',
            password='Password123!',
            first_name='Carol',
            last_name='Founder'
        )
        client = Client()
        client.login(email='carol@newtenant.com', password='Password123!')
        
        response = client.post(reverse('businesses:onboarding'), {
            'name': 'Gamma Supermarket',
            'business_type': 'supermarket',
            'email': 'contact@gamma.com',
            'phone': '+15551234567',
            'country': 'United States',
            'currency': 'USD',
            'currency_symbol': '$',
            'default_tax_rate': 5.0,
            'invoice_prefix': 'GAM-',
            'timezone': 'UTC',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        created_business = Business.objects.filter(name='Gamma Supermarket').first()
        self.assertIsNotNone(created_business)
        membership = BusinessMembership.objects.filter(user=new_user, business=created_business).first()
        self.assertIsNotNone(membership)
        self.assertTrue(membership.is_owner)
        self.assertEqual(membership.role, 'owner')

    def test_business_settings_update(self):
        self.client_a.login(email='alice@tenanta.com', password='Password123!')
        # Force session active business
        session = self.client_a.session
        session['active_business_id'] = str(self.business_a.id)
        session.save()

        response = self.client_a.post(reverse('businesses:settings'), {
            'name': 'Alpha Retail Corp (Updated)',
            'business_type': 'retail',
            'country': 'United States',
            'currency': 'USD',
            'currency_symbol': '$',
            'default_tax_rate': 8.5,
            'invoice_prefix': 'ALPH-',
            'fiscal_year_start_month': 1,
            'timezone': 'UTC',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        self.business_a.refresh_from_db()
        self.assertEqual(self.business_a.name, 'Alpha Retail Corp (Updated)')
        self.assertEqual(float(self.business_a.default_tax_rate), 8.5)

    def test_cross_tenant_isolation_blocked(self):
        """CRITICAL: User from Tenant A must NOT be able to switch to or access Tenant B"""
        self.client_a.login(email='alice@tenanta.com', password='Password123!')

        # Attempt to switch to Business B
        response = self.client_a.get(reverse('businesses:switch', kwargs={'business_id': self.business_b.id}), follow=True)
        self.assertEqual(response.status_code, 200)

        # Active business in session must NOT be business_b
        self.assertNotEqual(self.client_a.session.get('active_business_id'), str(self.business_b.id))
        self.assertContains(response, 'You do not have access to that business workspace')

    def test_workspace_listing(self):
        self.client_a.login(email='alice@tenanta.com', password='Password123!')
        response = self.client_a.get(reverse('businesses:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Alpha Retail Corp')
        self.assertNotContains(response, 'Beta Wholesale Logistics')
