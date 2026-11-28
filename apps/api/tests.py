from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.customers.models import Customer

class RestApiTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Business A setup
        self.user_a = User.objects.create_user(
            email='api_a@company.com',
            password='Password123!',
            first_name='Alice'
        )
        self.business_a = Business.objects.create(name='Tenant Alpha', slug='tenant-alpha')
        BusinessMembership.objects.create(user=self.user_a, business=self.business_a, role='owner', is_owner=True)
        self.product_a = Product.objects.create(
            business=self.business_a,
            name='Alpha Widget',
            sku='ALPHA-01',
            selling_price=50.00
        )

        # Business B setup
        self.user_b = User.objects.create_user(
            email='api_b@company.com',
            password='Password123!',
            first_name='Bob'
        )
        self.business_b = Business.objects.create(name='Tenant Beta', slug='tenant-beta')
        BusinessMembership.objects.create(user=self.user_b, business=self.business_b, role='owner', is_owner=True)
        self.product_b = Product.objects.create(
            business=self.business_b,
            name='Beta Gadget',
            sku='BETA-01',
            selling_price=99.00
        )

    def test_unauthenticated_api_request_rejected(self):
        response = self.client.get(reverse('api:product-list'))
        self.assertIn(response.status_code, [401, 403])

    def test_tenant_a_api_product_list(self):
        self.client.force_login(self.user_a)
        session = self.client.session
        session['active_business_id'] = str(self.business_a.id)
        session.save()

        response = self.client.get(reverse('api:product-list'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        results = data.get('results', data)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['sku'], 'ALPHA-01')

    def test_cross_tenant_api_isolation(self):
        # User A authenticates and requests Product B
        self.client.force_login(self.user_a)
        session = self.client.session
        session['active_business_id'] = str(self.business_a.id)
        session.save()

        # List should not contain Beta Gadget
        response = self.client.get(reverse('api:product-list'))
        skus = [p['sku'] for p in response.json().get('results', response.json())]
        self.assertIn('ALPHA-01', skus)
        self.assertNotIn('BETA-01', skus)

        # Direct detail request for product B should return 404 Not Found
        detail_response = self.client.get(reverse('api:product-detail', kwargs={'pk': self.product_b.id}))
        self.assertEqual(detail_response.status_code, 404)

    def test_api_create_customer(self):
        self.client.force_login(self.user_a)
        session = self.client.session
        session['active_business_id'] = str(self.business_a.id)
        session.save()

        payload = {
            'name': 'API Client Corp',
            'email': 'client@corp.com',
            'phone': '+1234567890',
            'company_name': 'Client Corp',
            'city': 'San Francisco'
        }
        response = self.client.post(reverse('api:customer-list'), data=payload, content_type='application/json')
        self.assertEqual(response.status_code, 201)
        
        # Verify customer belongs to Business A
        cust = Customer.objects.get(email='client@corp.com')
        self.assertEqual(cust.business, self.business_a)
