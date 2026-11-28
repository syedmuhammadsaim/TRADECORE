from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product, Category, Unit

class ProductManagementTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='inventory@tradecore.io',
            password='Password123!',
            first_name='Stock',
            last_name='Manager'
        )
        self.business = Business.objects.create(name='Test Retailer Corp')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='inventory_manager',
            is_active=True
        )
        self.client = Client()
        self.client.login(email='inventory@tradecore.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_create_product_with_initial_stock(self):
        response = self.client.post(reverse('products:create'), {
            'name': 'Wireless Barcode Scanner',
            'sku': 'SCAN-001',
            'barcode': '123456789012',
            'purchase_price': 45.00,
            'selling_price': 89.99,
            'tax_rate': 5.0,
            'discount_rate': 0.0,
            'alert_quantity': 5.0,
            'initial_stock': 25.0,
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        product = Product.objects.filter(sku='SCAN-001', business=self.business).first()
        self.assertIsNotNone(product)
        self.assertEqual(product.total_stock, 25.0)

    def test_product_list_view(self):
        Product.objects.create(
            business=self.business,
            name='Thermal Receipt Paper',
            sku='ROLL-80',
            selling_price=2.50
        )
        response = self.client.get(reverse('products:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Thermal Receipt Paper')
        self.assertContains(response, 'ROLL-80')
