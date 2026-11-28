import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.customers.models import Customer
from apps.sales.models import Sale, SaleItem, SalePayment

class SalesAndPOSTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='cashier@tradecore.io',
            password='Password123!',
            first_name='POS',
            last_name='Operator'
        )
        self.business = Business.objects.create(name='Acme Supermarket')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='sales_staff',
            is_active=True
        )
        self.warehouse = Warehouse.objects.create(
            business=self.business,
            name='Storefront Terminal 1',
            code='ST-01',
            is_primary=True
        )
        self.product = Product.objects.create(
            business=self.business,
            name='Organic Green Tea',
            sku='TEA-001',
            selling_price=Decimal('10.00'),
            tax_rate=Decimal('10.00') # 10%
        )
        # Seed 50 units in warehouse
        self.stock = Stock.objects.create(
            business=self.business,
            warehouse=self.warehouse,
            product=self.product,
            quantity=Decimal('50.00')
        )
        self.customer = Customer.objects.create(
            business=self.business,
            name='Regular Buyer',
            phone='+1555999888'
        )
        self.client = Client()
        self.client.login(email='cashier@tradecore.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_pos_checkout_success(self):
        # Buy 5 units: Subtotal = 50.00, Tax = 5.00, Total = 55.00. Paid = 55.00
        payload = {
            'warehouse_id': str(self.warehouse.id),
            'customer_id': str(self.customer.id),
            'payment_method': 'cash',
            'paid_amount': 55.00,
            'discount_amount': 0.00,
            'items': [
                {
                    'product_id': str(self.product.id),
                    'quantity': 5,
                    'unit_price': 10.00,
                }
            ]
        }
        response = self.client.post(
            reverse('sales:pos_checkout'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])

        # 1. Verify stock decremented: 50 - 5 = 45
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal('45.00'))

        # 2. Verify sale record
        sale = Sale.objects.get(id=data['invoice_id'])
        self.assertEqual(sale.total_amount, Decimal('55.00'))
        self.assertEqual(sale.payment_status, 'paid')

        # 3. Verify stock movement audit
        movement = StockMovement.objects.filter(product=self.product, movement_type='sale').first()
        self.assertIsNotNone(movement)
        self.assertEqual(movement.quantity_change, Decimal('-5.00'))
        self.assertEqual(movement.balance_after, Decimal('45.00'))

    def test_pos_checkout_insufficient_stock_fails(self):
        # Try to buy 60 units when only 50 exist and allow_negative_stock is False
        payload = {
            'warehouse_id': str(self.warehouse.id),
            'payment_method': 'cash',
            'paid_amount': 600.00,
            'items': [{'product_id': str(self.product.id), 'quantity': 60}]
        }
        response = self.client.post(
            reverse('sales:pos_checkout'),
            data=json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('Insufficient stock', response.json()['error'])
        # Stock untouched
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, Decimal('50.00'))

    def test_sale_return_and_restock(self):
        # First make a sale
        sale = Sale.objects.create(
            business=self.business,
            invoice_number='INV-TEST-01',
            warehouse=self.warehouse,
            total_amount=Decimal('20.00'),
            paid_amount=Decimal('20.00'),
            status='completed'
        )
        SaleItem.objects.create(
            sale=sale,
            product=self.product,
            quantity=Decimal('2.00'),
            unit_price=Decimal('10.00'),
            total_amount=Decimal('20.00')
        )

        initial_stock = self.stock.quantity

        # Sales staff is blocked by permission check
        blocked_response = self.client.post(reverse('sales:return', kwargs={'sale_id': sale.id}), {
            'reason': 'Attempted return without manager role',
            'restock': 'on'
        })
        self.assertEqual(blocked_response.status_code, 403)

        # Upgrade membership role to manager to approve return
        self.membership.role = 'manager'
        self.membership.save()

        # Process return with restock checked
        response = self.client.post(reverse('sales:return', kwargs={'sale_id': sale.id}), {
            'reason': 'Customer requested refund',
            'restock': 'on'
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        # Verify stock incremented by 2
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.quantity, initial_stock + Decimal('2.00'))

        # Verify sale status updated
        sale.refresh_from_db()
        self.assertEqual(sale.status, 'refunded')
