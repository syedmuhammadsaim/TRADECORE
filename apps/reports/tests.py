from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product
from apps.inventory.models import Warehouse, Stock
from apps.sales.models import Sale, SaleItem

class ReportsAndExportsTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='auditor@tradecore.io',
            password='Password123!',
            first_name='Financial',
            last_name='Analyst'
        )
        self.business = Business.objects.create(name='Analytics Corp')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='owner',
            is_active=True
        )
        self.warehouse = Warehouse.objects.create(
            business=self.business,
            name='Analytics WH',
            code='AN-01',
            is_primary=True
        )
        self.product = Product.objects.create(
            business=self.business,
            name='Enterprise Server Blade',
            sku='SRV-01',
            purchase_price=Decimal('500.00'),
            selling_price=Decimal('1200.00')
        )
        # Create a sale
        self.sale = Sale.objects.create(
            business=self.business,
            invoice_number='INV-AN-1001',
            warehouse=self.warehouse,
            subtotal=Decimal('1200.00'),
            total_amount=Decimal('1200.00'),
            paid_amount=Decimal('1200.00'),
            status='completed',
            payment_status='paid'
        )
        SaleItem.objects.create(
            sale=self.sale,
            product=self.product,
            quantity=Decimal('1.00'),
            unit_price=Decimal('1200.00'),
            total_amount=Decimal('1200.00')
        )
        self.client = Client()
        self.client.login(email='auditor@tradecore.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_reports_dashboard_view(self):
        response = self.client.get(reverse('reports:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Total Lifetime Revenue')

    def test_sales_report_html_view(self):
        response = self.client.get(reverse('reports:sales'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'INV-AN-1001')

    def test_sales_report_csv_export(self):
        response = self.client.get(reverse('reports:sales') + '?export=csv')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertIn('INV-AN-1001', response.content.decode('utf-8'))

    def test_sales_report_excel_export(self):
        response = self.client.get(reverse('reports:sales') + '?export=excel')
        self.assertEqual(response.status_code, 200)
        self.assertIn('spreadsheetml', response['Content-Type'])
        self.assertTrue(len(response.content) > 1000)

    def test_sales_report_pdf_export(self):
        response = self.client.get(reverse('reports:sales') + '?export=pdf')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertTrue(response.content.startswith(b'%PDF'))

    def test_inventory_valuation_report(self):
        Stock.objects.create(
            business=self.business,
            warehouse=self.warehouse,
            product=self.product,
            quantity=Decimal('10.00')
        )
        response = self.client.get(reverse('reports:inventory'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enterprise Server Blade')
