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


class Phase6ExpandedAPIAnd8RolesTestSuite(TestCase):
    def setUp(self):
        self.business = Business.objects.create(name='QA Enterprise', slug='qa-enterprise')
        self.roles = [
            'platform_admin', 'owner', 'admin', 'manager',
            'accountant', 'inventory_manager', 'sales_staff', 'employee'
        ]
        self.users = {}
        for r in self.roles:
            u = User.objects.create_user(
                email=f'{r}@qa.test', password='Password123!',
                first_name=r.title(), is_platform_admin=(r == 'platform_admin'),
                is_superuser=(r == 'platform_admin')
            )
            BusinessMembership.objects.create(
                user=u, business=self.business, role=r, is_owner=(r == 'owner')
            )
            self.users[r] = u

    def test_openapi_swagger_and_expanded_endpoints(self):
        c = Client()
        schema_resp = c.get(reverse('api:openapi_schema'))
        self.assertEqual(schema_resp.status_code, 200)
        self.assertEqual(schema_resp.json()['openapi'], '3.0.3')
        self.assertEqual(c.get(reverse('api:swagger_docs')).status_code, 200)

        c.force_login(self.users['owner'])
        for ep in ['category-list', 'stock-list', 'purchase-list', 'expense-list', 'journal-list', 'branch-list', 'employee-list', 'webhook-list']:
            self.assertEqual(c.get(reverse(f'api:{ep}')).status_code, 200)

        # Create webhook
        wh_resp = c.post(reverse('api:webhook-list'), data={
            'name': 'ERP Sync', 'url': 'https://example.com/hook', 'events': ['sale.created']
        }, content_type='application/json')
        self.assertEqual(wh_resp.status_code, 201)
        self.assertTrue(wh_resp.json()['secret'].startswith('whsec_'))

    def test_all_8_roles_rbac_boundaries(self):
        # 1. Platform Admin can access SaaS Command Centre; ordinary owner/employee cannot
        c = Client()
        c.force_login(self.users['platform_admin'])
        self.assertEqual(c.get(reverse('subscriptions:platform_dashboard')).status_code, 200)

        for non_platform_role in ['owner', 'admin', 'manager', 'accountant', 'inventory_manager', 'sales_staff', 'employee']:
            c.force_login(self.users[non_platform_role])
            resp = c.get(reverse('subscriptions:platform_dashboard'))
            self.assertNotEqual(resp.status_code, 200, f"{non_platform_role} must not access platform_dashboard")

        # 2. Accountant can access Journal Entries; Sales Staff & Employee cannot (403)
        c.force_login(self.users['accountant'])
        self.assertEqual(c.get(reverse('finance:journals')).status_code, 200)

        for restricted in ['sales_staff', 'employee', 'inventory_manager']:
            c.force_login(self.users[restricted])
            self.assertEqual(c.get(reverse('finance:journals')).status_code, 403)

        # 3. Sales Staff can access POS Terminal
        c.force_login(self.users['sales_staff'])
        self.assertEqual(c.get(reverse('sales:pos')).status_code, 200)

        # 4. Inventory Manager can access Inventory & Batches
        c.force_login(self.users['inventory_manager'])
        self.assertEqual(c.get(reverse('inventory:batches')).status_code, 200)
