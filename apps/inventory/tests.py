from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock, StockMovement

class InventoryManagementTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='warehousing@tradecore.io',
            password='Password123!',
            first_name='Warehouse',
            last_name='Supervisor'
        )
        self.business = Business.objects.create(name='Global Logistics Corp')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='manager',
            is_active=True
        )
        self.wh_main = Warehouse.objects.create(
            business=self.business,
            name='Central Depot',
            code='DEPOT-01',
            is_primary=True
        )
        self.wh_branch = Warehouse.objects.create(
            business=self.business,
            name='Branch Downtown',
            code='BRANCH-01'
        )
        self.product = Product.objects.create(
            business=self.business,
            name='Industrial Pallet Wrap',
            sku='WRAP-01',
            selling_price=15.00
        )
        self.client = Client()
        self.client.login(email='warehousing@tradecore.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_stock_adjustment_and_movement_audit(self):
        # Adjust stock +50 units
        response = self.client.post(reverse('inventory:adjust'), {
            'warehouse': str(self.wh_main.id),
            'product': str(self.product.id),
            'adjustment_type': 'adjustment_add',
            'quantity': 50.0,
            'reason': 'Audit reconciliation: found 50 extra rolls',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        stock = Stock.objects.get(warehouse=self.wh_main, product=self.product)
        self.assertEqual(stock.quantity, 50.0)

        movement = StockMovement.objects.filter(product=self.product, warehouse=self.wh_main).first()
        self.assertIsNotNone(movement)
        self.assertEqual(movement.quantity_change, 50.0)
        self.assertEqual(movement.balance_after, 50.0)

    def test_inter_warehouse_stock_transfer(self):
        # Seed 100 units in wh_main
        Stock.objects.create(
            business=self.business,
            warehouse=self.wh_main,
            product=self.product,
            quantity=100.0
        )

        response = self.client.post(reverse('inventory:transfer'), {
            'from_warehouse': str(self.wh_main.id),
            'to_warehouse': str(self.wh_branch.id),
            'product': str(self.product.id),
            'quantity': 30.0,
            'notes': 'Transfer to restock downtown branch',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        main_stock = Stock.objects.get(warehouse=self.wh_main, product=self.product)
        branch_stock = Stock.objects.get(warehouse=self.wh_branch, product=self.product)
        self.assertEqual(main_stock.quantity, 70.0)
        self.assertEqual(branch_stock.quantity, 30.0)
