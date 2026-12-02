from decimal import Decimal
from datetime import date, timedelta
from django.test import TestCase, Client
from django.urls import reverse

from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock, ProductBatch, SerialNumber, StockTransferRequest, StockCount
from apps.customers.models import Customer, CustomerGroup
from apps.suppliers.models import Supplier
from apps.sales.models import Quotation, SalesOrder, DeliveryChallan, CreditNote
from apps.purchases.models import Purchase, PurchaseItem, PurchaseRequisition, GoodsReceivedNote, DebitNote


class Phase2InventorySalesProcurementTestSuite(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='owner2@erp.test', password='Password123!', first_name='ERP', last_name='Owner'
        )
        self.business = Business.objects.create(name='ERP Biz', business_type='wholesale', email='biz@erp.test')
        BusinessMembership.objects.create(user=self.owner, business=self.business, role='owner', is_owner=True)

        self.wh1 = Warehouse.objects.create(business=self.business, name='WH-1', code='W1', is_primary=True)
        self.wh2 = Warehouse.objects.create(business=self.business, name='WH-2', code='W2')
        self.product = Product.objects.create(
            business=self.business, name='Router X', sku='RTX-1',
            purchase_price=Decimal('40.00'), selling_price=Decimal('80.00')
        )
        Stock.objects.create(business=self.business, warehouse=self.wh1, product=self.product, quantity=Decimal('20.00'))

        self.customer = Customer.objects.create(business=self.business, name='NetCorp', current_balance=Decimal('100.00'))
        self.supplier = Supplier.objects.create(business=self.business, company_name='Cisco Dist', current_balance=Decimal('200.00'))

        self.client = Client()
        self.client.force_login(self.owner)

    def test_batches_serials_counts_and_transfer_approvals(self):
        # Batch + Writeoff
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        self.client.post(reverse('inventory:batches'), {
            'product': self.product.id, 'warehouse': self.wh1.id,
            'batch_number': 'B-EXP-1', 'quantity': '5', 'unit_cost': '40.00', 'expiry_date': yesterday
        })
        batch = ProductBatch.objects.get(batch_number='B-EXP-1')
        self.assertTrue(batch.is_expired)
        self.client.post(reverse('inventory:batch_writeoff', args=[batch.id]))
        batch.refresh_from_db()
        self.assertEqual(batch.quantity, Decimal('0.00'))

        # Serial number
        self.client.post(reverse('inventory:serials'), {
            'product': self.product.id, 'warehouse': self.wh1.id, 'serial_number': 'SN-9001'
        })
        self.assertTrue(SerialNumber.objects.filter(serial_number='SN-9001').exists())

        # Physical stock count reconciliation (20 -> 18)
        self.client.post(reverse('inventory:counts'), {
            'warehouse': self.wh1.id, 'product': self.product.id, 'counted_quantity': '18'
        })
        stock = Stock.objects.get(warehouse=self.wh1, product=self.product)
        self.assertEqual(stock.quantity, Decimal('18.00'))

        # Transfer approval (18 -> 13 in wh1, 5 in wh2)
        self.client.post(reverse('inventory:transfer_approvals'), {
            'from_warehouse': self.wh1.id, 'to_warehouse': self.wh2.id,
            'product': self.product.id, 'quantity': '5'
        })
        trf = StockTransferRequest.objects.first()
        self.client.post(reverse('inventory:transfer_approve', args=[trf.id]))
        trf.refresh_from_db()
        self.assertEqual(trf.status, 'approved')
        self.assertEqual(Stock.objects.get(warehouse=self.wh2, product=self.product).quantity, Decimal('5.00'))

    def test_quotations_orders_challans_credit_notes_and_aging(self):
        self.client.post(reverse('sales:quotations'), {
            'customer': self.customer.id, 'warehouse': self.wh1.id,
            'product': self.product.id, 'quantity': '2', 'unit_price': '80.00'
        })
        q = Quotation.objects.first()
        self.client.post(reverse('sales:quotation_convert', args=[q.id]))
        so = SalesOrder.objects.first()
        self.assertEqual(so.status, 'confirmed')
        self.assertEqual(Stock.objects.get(warehouse=self.wh1, product=self.product).reserved_quantity, Decimal('2.00'))

        self.client.post(reverse('sales:order_challan', args=[so.id]), {'vehicle_number': 'TRK-55'})
        self.assertTrue(DeliveryChallan.objects.filter(sales_order=so, status='dispatched').exists())

        self.client.post(reverse('sales:credit_notes'), {
            'customer': self.customer.id, 'amount': '25.00', 'reason': 'Promo adjustment'
        })
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.current_balance, Decimal('75.00'))
        self.assertEqual(self.client.get(reverse('customers:aging')).status_code, 200)

    def test_requisitions_grns_and_debit_notes(self):
        self.client.post(reverse('purchases:requisitions'), {
            'warehouse': self.wh1.id, 'product': self.product.id, 'quantity': '10', 'estimated_cost': '40.00'
        })
        pr = PurchaseRequisition.objects.first()
        self.client.post(reverse('purchases:requisition_approve', args=[pr.id]))
        pr.refresh_from_db()
        self.assertEqual(pr.status, 'approved')

        po = Purchase.objects.create(
            business=self.business, purchase_number='PO-9001', supplier=self.supplier,
            warehouse=self.wh1, status='ordered', total_amount=Decimal('400.00')
        )
        PurchaseItem.objects.create(
            purchase=po, product=self.product, quantity=Decimal('10.00'),
            unit_cost=Decimal('40.00'), total_amount=Decimal('400.00')
        )
        self.client.post(reverse('purchases:grns'), {'purchase': po.id, 'quantity_received': '4'})
        po.refresh_from_db()
        self.assertEqual(po.status, 'partial')
        self.assertTrue(GoodsReceivedNote.objects.filter(purchase=po).exists())

        self.client.post(reverse('purchases:debit_notes'), {
            'supplier': self.supplier.id, 'amount': '50.00', 'reason': 'Damaged box'
        })
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.current_balance, Decimal('150.00'))
