from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.suppliers.models import Supplier
from apps.purchases.models import Purchase

class PurchasesTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='procurement@tradecore.io',
            password='Password123!',
            first_name='Buyer',
            last_name='Agent'
        )
        self.business = Business.objects.create(name='Trade Global Corp')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='manager',
            is_active=True
        )
        self.warehouse = Warehouse.objects.create(
            business=self.business,
            name='Receiving Warehouse',
            code='REC-01',
            is_primary=True
        )
        self.supplier = Supplier.objects.create(
            business=self.business,
            company_name='Reliable Factory Supplies LLC',
            current_balance=Decimal('0.00')
        )
        self.product = Product.objects.create(
            business=self.business,
            name='Steel Fasteners Box',
            sku='FAST-01',
            purchase_price=Decimal('15.00')
        )
        self.client = Client()
        self.client.login(email='procurement@tradecore.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_purchase_creation_receives_stock_and_updates_payable(self):
        # Order 40 boxes at $15 each = $600. Pay $200 at receiving -> $400 unpaid added to supplier balance
        response = self.client.post(reverse('purchases:create'), {
            'supplier': str(self.supplier.id),
            'warehouse': str(self.warehouse.id),
            'paid_amount': '200.00',
            'payment_method': 'bank_transfer',
            'product_id[]': [str(self.product.id)],
            'quantity[]': ['40'],
            'unit_cost[]': ['15.00'],
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        # 1. Verify stock received
        stock = Stock.objects.get(warehouse=self.warehouse, product=self.product)
        self.assertEqual(stock.quantity, Decimal('40.00'))

        # 2. Verify stock movement
        movement = StockMovement.objects.filter(product=self.product, movement_type='purchase').first()
        self.assertIsNotNone(movement)
        self.assertEqual(movement.quantity_change, Decimal('40.00'))

        # 3. Verify supplier payable balance updated (0 + 400 = 400)
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.current_balance, Decimal('400.00'))

        # 4. Verify purchase status
        purchase = Purchase.objects.filter(supplier=self.supplier).first()
        self.assertIsNotNone(purchase)
        self.assertEqual(purchase.total_amount, Decimal('600.00'))
        self.assertEqual(purchase.paid_amount, Decimal('200.00'))
        self.assertEqual(purchase.payment_status, 'partial')
