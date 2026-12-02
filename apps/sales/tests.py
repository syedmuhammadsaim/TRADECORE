import json
from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse

from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock
from apps.customers.models import Customer
from apps.sales.models import (
    CashRegister, CashierShift, CashDrawerMovement, ParkedOrder,
    Sale, SalePayment, SaleReturn
)


class Phase1POSSalesTestSuite(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='owner@pos.test', password='Password123!', first_name='Owner', last_name='User'
        )
        self.staff = User.objects.create_user(
            email='staff@pos.test', password='Password123!', first_name='Cashier', last_name='Staff'
        )
        self.other_user = User.objects.create_user(
            email='other@tenant.test', password='Password123!', first_name='Other', last_name='Tenant'
        )

        self.business = Business.objects.create(
            name='Copper Retail Co', business_type='retail', email='co@pos.test', allow_negative_stock=False
        )
        self.other_business = Business.objects.create(
            name='Isolated Biz', business_type='retail', email='iso@tenant.test'
        )

        BusinessMembership.objects.create(user=self.owner, business=self.business, role='owner', is_owner=True)
        BusinessMembership.objects.create(user=self.staff, business=self.business, role='sales_staff')
        BusinessMembership.objects.create(user=self.other_user, business=self.other_business, role='owner', is_owner=True)

        self.warehouse = Warehouse.objects.create(business=self.business, name='Main WH', code='WH-1', is_primary=True)
        self.product = Product.objects.create(
            business=self.business, name='Ledger Book', sku='LB-01', barcode='123456',
            purchase_price=Decimal('10.00'), selling_price=Decimal('25.00'), tax_rate=Decimal('0.00')
        )
        Stock.objects.create(business=self.business, warehouse=self.warehouse, product=self.product, quantity=Decimal('50.00'))

        self.customer = Customer.objects.create(
            business=self.business, name='VIP Client', phone='555-0100', credit_limit=Decimal('100.00')
        )
        self.register = CashRegister.objects.create(
            business=self.business, name='Counter 1', code='REG-01', warehouse=self.warehouse
        )

        self.client = Client()

    def test_cash_register_shift_lifecycle_and_reconciliation(self):
        self.client.force_login(self.owner)
        # Open shift
        resp = self.client.post(reverse('sales:shift_open', args=[self.register.id]), {'opening_balance': '100.00'})
        self.assertEqual(resp.status_code, 302)
        shift = CashierShift.objects.get(register=self.register, status='open')
        self.assertEqual(shift.opening_balance, Decimal('100.00'))

        # Cash In 50, Cash Out 20
        self.client.post(reverse('sales:drawer_movement', args=[shift.id]), {
            'movement_type': 'cash_in', 'amount': '50.00', 'reason': 'Extra change'
        })
        self.client.post(reverse('sales:drawer_movement', args=[shift.id]), {
            'movement_type': 'cash_out', 'amount': '20.00', 'reason': 'Courier fee'
        })
        shift.refresh_from_db()
        self.assertEqual(shift.expected_balance, Decimal('130.00'))

        # Split payment checkout (2 qty * $25 = $50 -> $30 cash + $20 card)
        checkout_resp = self.client.post(
            reverse('sales:pos_checkout'),
            data=json.dumps({
                'idempotency_key': 'idem-shift-1',
                'warehouse_id': str(self.warehouse.id),
                'payments': [
                    {'payment_method': 'cash', 'amount': 30.00},
                    {'payment_method': 'card', 'amount': 20.00},
                ],
                'items': [{'product_id': str(self.product.id), 'quantity': 2}]
            }),
            content_type='application/json'
        )
        self.assertEqual(checkout_resp.status_code, 200)
        shift.refresh_from_db()
        # Expected cash = 100 + 50 - 20 + 30 = 160.00
        self.assertEqual(shift.expected_balance, Decimal('160.00'))

        # Close shift with counted 155.00 -> discrepancy -5.00
        self.client.post(reverse('sales:shift_close', args=[shift.id]), {'closing_balance': '155.00'})
        shift.refresh_from_db()
        self.assertEqual(shift.status, 'closed')
        self.assertEqual(shift.discrepancy, Decimal('-5.00'))

    def test_duplicate_transaction_prevention_idempotency(self):
        self.client.force_login(self.owner)
        payload = {
            'idempotency_key': 'unique-key-999',
            'warehouse_id': str(self.warehouse.id),
            'payment_method': 'cash',
            'paid_amount': 25.00,
            'items': [{'product_id': str(self.product.id), 'quantity': 1}]
        }
        r1 = self.client.post(reverse('sales:pos_checkout'), data=json.dumps(payload), content_type='application/json')
        r2 = self.client.post(reverse('sales:pos_checkout'), data=json.dumps(payload), content_type='application/json')
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 200)
        self.assertFalse(r1.json()['duplicate_prevented'])
        self.assertTrue(r2.json()['duplicate_prevented'])
        self.assertEqual(Sale.objects.for_business(self.business).count(), 1)
        stock = Stock.objects.get(warehouse=self.warehouse, product=self.product)
        self.assertEqual(stock.quantity, Decimal('49.00'))

    def test_discount_approval_and_credit_limit_enforcement(self):
        self.client.force_login(self.staff)
        # Staff tries 50% discount ($50 on $100) -> blocked (>10%)
        resp = self.client.post(
            reverse('sales:pos_checkout'),
            data=json.dumps({
                'warehouse_id': str(self.warehouse.id),
                'payment_method': 'cash',
                'paid_amount': 50.00,
                'discount_amount': 50.00,
                'items': [{'product_id': str(self.product.id), 'quantity': 4}]
            }),
            content_type='application/json'
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn('Manager or Owner approval', resp.json()['error'])

        # Credit limit check: customer credit_limit = 100.00, trying unpaid $125.00 (5 qty)
        resp_credit = self.client.post(
            reverse('sales:pos_checkout'),
            data=json.dumps({
                'warehouse_id': str(self.warehouse.id),
                'customer_id': str(self.customer.id),
                'payment_method': 'cash',
                'paid_amount': 0.00,
                'items': [{'product_id': str(self.product.id), 'quantity': 5}]
            }),
            content_type='application/json'
        )
        self.assertEqual(resp_credit.status_code, 400)
        self.assertIn('credit limit exceeded', resp_credit.json()['error'].lower())

    def test_park_resume_and_offline_sync_and_thermal_receipts(self):
        self.client.force_login(self.owner)
        # Park order
        park_resp = self.client.post(
            reverse('sales:pos_park'),
            data=json.dumps({
                'warehouse_id': str(self.warehouse.id),
                'reference_label': 'Table 7',
                'items': [{'product_id': str(self.product.id), 'quantity': 1, 'unit_price': 25.00}]
            }),
            content_type='application/json'
        )
        self.assertEqual(park_resp.status_code, 200)
        parked_id = park_resp.json()['parked_id']

        # Offline sync
        sync_resp = self.client.post(
            reverse('sales:pos_sync_offline'),
            data=json.dumps({
                'orders': [{
                    'idempotency_key': 'offline-sync-1',
                    'parked_order_id': parked_id,
                    'warehouse_id': str(self.warehouse.id),
                    'payment_method': 'digital',
                    'paid_amount': 25.00,
                    'items': [{'product_id': str(self.product.id), 'quantity': 1}]
                }]
            }),
            content_type='application/json'
        )
        self.assertEqual(sync_resp.status_code, 200)
        self.assertTrue(sync_resp.json()['results'][0]['success'])
        self.assertFalse(ParkedOrder.objects.filter(id=parked_id).exists())

        sale = Sale.objects.get(idempotency_key='offline-sync-1')
        self.assertEqual(self.client.get(reverse('sales:receipt', args=[sale.id]) + '?width=58mm').status_code, 200)
        self.assertEqual(self.client.get(reverse('sales:receipt', args=[sale.id]) + '?width=80mm').status_code, 200)

    def test_refund_approval_workflow_and_tenant_isolation(self):
        # Owner creates a sale
        self.client.force_login(self.owner)
        self.client.post(
            reverse('sales:pos_checkout'),
            data=json.dumps({
                'idempotency_key': 'refund-sale-1',
                'warehouse_id': str(self.warehouse.id),
                'payment_method': 'cash',
                'paid_amount': 25.00,
                'items': [{'product_id': str(self.product.id), 'quantity': 1}]
            }),
            content_type='application/json'
        )
        sale = Sale.objects.get(idempotency_key='refund-sale-1')

        # Staff requests return -> pending
        self.client.force_login(self.staff)
        self.client.post(reverse('sales:return', args=[sale.id]), {'reason': 'Defective', 'restock': 'on'})
        ret = SaleReturn.objects.get(sale=sale)
        self.assertEqual(ret.status, 'pending')
        sale.refresh_from_db()
        self.assertEqual(sale.status, 'completed')

        # Other tenant cannot access sale or registers
        self.client.force_login(self.other_user)
        self.assertEqual(self.client.get(reverse('sales:detail', args=[sale.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse('sales:receipt', args=[sale.id])).status_code, 404)

        # Owner approves return -> restocks & marks refunded
        self.client.force_login(self.owner)
        self.client.post(reverse('sales:return_approve', args=[ret.id]))
        ret.refresh_from_db()
        sale.refresh_from_db()
        self.assertEqual(ret.status, 'approved')
        self.assertEqual(sale.status, 'refunded')
