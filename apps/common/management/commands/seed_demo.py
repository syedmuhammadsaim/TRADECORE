import random
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction

from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Category, Unit, Product
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.customers.models import Customer
from apps.suppliers.models import Supplier
from apps.sales.models import Sale, SaleItem, SalePayment
from apps.purchases.models import Purchase, PurchaseItem, PurchasePayment
from apps.finance.models import Account, ExpenseCategory, Expense, FinancialTransaction
from apps.branches.models import Branch
from apps.employees.models import Department, EmployeeProfile
from apps.subscriptions.models import Plan, Subscription, SubscriptionInvoice
from apps.subscriptions.services import get_or_create_default_plans
from apps.audit.services import log_audit_event
from apps.support.models import SupportTicket, TicketReply

class Command(BaseCommand):
    help = "Seeds a complete enterprise demo business (Apex Global Trading Ltd) with products, sales, inventory, and finance."

    @transaction.atomic
    def handle(self, *args, **options):
        self.stdout.write("Initializing TRADECORE Enterprise Demo Seeder...")

        # 1. Platform Super Admin & Owner
        owner, created = User.objects.get_or_create(
            email='admin@apexglobal.com',
            defaults={
                'first_name': 'Alexander',
                'last_name': 'Sterling',
                'is_staff': True,
                'is_superuser': True,
                'is_platform_admin': True,
                'is_verified': True,
                'status': 'active',
            }
        )
        owner.set_password('ApexTrade2026!')
        owner.save()

        manager, _ = User.objects.get_or_create(
            email='manager@apexglobal.com',
            defaults={'first_name': 'Sarah', 'last_name': 'Jenkins', 'is_verified': True}
        )
        manager.set_password('ApexTrade2026!')
        manager.save()

        sales_user, _ = User.objects.get_or_create(
            email='sales@apexglobal.com',
            defaults={'first_name': 'David', 'last_name': 'Chen', 'is_verified': True}
        )
        sales_user.set_password('ApexTrade2026!')
        sales_user.save()

        # 2. Business Tenant
        business, created = Business.objects.get_or_create(
            slug='apex-global-trading',
            defaults={
                'name': 'Apex Global Trading Ltd',
                'business_type': 'wholesale',
                'email': 'contact@apexglobal.com',
                'phone': '+1 (800) 555-APEX',
                'website': 'https://apexglobal.trade',
                'address': '450 Lexington Avenue, Suite 2800',
                'city': 'New York',
                'country': 'United States',
                'currency': 'USD',
                'currency_symbol': '$',
                'tax_number': 'US-EIN-94812391',
                'default_tax_rate': Decimal('8.50'),
                'is_active': True,
            }
        )

        # 3. Memberships
        BusinessMembership.objects.get_or_create(
            user=owner, business=business,
            defaults={'role': 'owner', 'is_owner': True}
        )
        BusinessMembership.objects.get_or_create(
            user=manager, business=business,
            defaults={'role': 'manager'}
        )
        BusinessMembership.objects.get_or_create(
            user=sales_user, business=business,
            defaults={'role': 'sales_staff'}
        )

        # 4. Subscription Plan
        get_or_create_default_plans()
        growth_plan = Plan.objects.get(slug='growth-pro')
        Subscription.objects.update_or_create(
            business=business,
            defaults={
                'plan': growth_plan,
                'status': 'active',
                'billing_cycle': 'monthly',
                'start_date': timezone.now(),
                'end_date': timezone.now() + timezone.timedelta(days=365),
                'auto_renew': True,
            }
        )

        # 5. Warehouses & Branches
        wh_main, _ = Warehouse.objects.get_or_create(
            business=business, code='WH-NYC-01',
            defaults={
                'name': 'East Coast Distribution Center',
                'address': 'Port of Elizabeth Industrial Park, NJ',
                'is_primary': True
            }
        )
        wh_depot, _ = Warehouse.objects.get_or_create(
            business=business, code='WH-NYC-02',
            defaults={
                'name': 'Manhattan Express Hub',
                'address': '12th Ave Logistics Dock, NY',
                'is_primary': False
            }
        )

        branch_hq, _ = Branch.objects.get_or_create(
            business=business, code='BR-01',
            defaults={
                'name': 'Flagship Commercial Center',
                'address': 'Lexington Ave Showroom',
                'default_warehouse': wh_main,
                'manager': manager,
                'is_main': True,
            }
        )

        # 6. Categories & Units
        cat_servers, _ = Category.objects.get_or_create(business=business, slug='datacenter-servers', defaults={'name': 'Datacenter & Server Tech'})
        cat_networking, _ = Category.objects.get_or_create(business=business, slug='networking-telecom', defaults={'name': 'High-Speed Networking'})
        cat_workstations, _ = Category.objects.get_or_create(business=business, slug='workstations', defaults={'name': 'Executive Workstations'})

        u_pcs, _ = Unit.objects.get_or_create(business=business, short_name='pcs', defaults={'name': 'Piece'})
        u_box, _ = Unit.objects.get_or_create(business=business, short_name='box', defaults={'name': 'Box / Carton'})

        # 7. Products
        demo_products = [
            {'name': 'Cisco Catalyst 9300 48-Port Switch', 'sku': 'CIS-9300-48P', 'barcode': '889728109201', 'cat': cat_networking, 'cost': Decimal('1850.00'), 'price': Decimal('2890.00'), 'stock': 24},
            {'name': 'Dell PowerEdge R750 2U Rack Server', 'sku': 'DELL-R750-X1', 'barcode': '884116391024', 'cat': cat_servers, 'cost': Decimal('3200.00'), 'price': Decimal('4950.00'), 'stock': 12},
            {'name': 'Lenovo ThinkStation P620 Threadripper', 'sku': 'LNV-P620-TR', 'barcode': '195348201948', 'cat': cat_workstations, 'cost': Decimal('2100.00'), 'price': Decimal('3150.00'), 'stock': 18},
            {'name': 'Ubiquiti UniFi Dream Machine Pro', 'sku': 'UBNT-UDM-PRO', 'barcode': '810354029410', 'cat': cat_networking, 'cost': Decimal('260.00'), 'price': Decimal('399.00'), 'stock': 45},
            {'name': 'APC Smart-UPS 3000VA LCD RM 2U', 'sku': 'APC-SMT3000', 'barcode': '731304268680', 'cat': cat_servers, 'cost': Decimal('890.00'), 'price': Decimal('1340.00'), 'stock': 15},
            {'name': 'Dell UltraSharp 38" Curved 4K Monitor', 'sku': 'DELL-U3821DW', 'barcode': '884116382019', 'cat': cat_workstations, 'cost': Decimal('780.00'), 'price': Decimal('1180.00'), 'stock': 30},
        ]

        created_prods = []
        for p in demo_products:
            prod, _ = Product.objects.get_or_create(
                business=business, sku=p['sku'],
                defaults={
                    'name': p['name'],
                    'barcode': p['barcode'],
                    'category': p['cat'],
                    'unit': u_pcs,
                    'purchase_price': p['cost'],
                    'selling_price': p['price'],
                    'tax_rate': Decimal('8.50'),
                    'alert_quantity': 5,
                    'is_active': True,
                }
            )
            created_prods.append(prod)

            # Inbound Stock & Stock Ledger
            stk, _ = Stock.objects.get_or_create(
                business=business, product=prod, warehouse=wh_main,
                defaults={'quantity': p['stock']}
            )
            if not StockMovement.objects.filter(product=prod, warehouse=wh_main).exists():
                StockMovement.objects.create(
                    business=business,
                    product=prod,
                    warehouse=wh_main,
                    movement_type='purchase',
                    quantity_change=p['stock'],
                    balance_after=p['stock'],
                    reference_id='INITIAL-INVENTORY',
                    notes='Initial warehouse stock procurement receipt.',
                    created_by=owner
                )

        # 8. Customers
        c1, _ = Customer.objects.get_or_create(
            business=business, customer_code='CUST-1001',
            defaults={
                'name': 'Meridian Financial Systems',
                'email': 'procurement@meridianfin.com',
                'phone': '+1 (212) 555-8900',
                'company_name': 'Meridian Capital Partners',
                'city': 'New York',
                'tax_number': 'US-NY-778899',
                'credit_limit': Decimal('100000.00'),
                'current_balance': Decimal('5780.00'),
            }
        )
        c2, _ = Customer.objects.get_or_create(
            business=business, customer_code='CUST-1002',
            defaults={
                'name': 'Vanguard BioTech Laboratories',
                'email': 'orders@vanguardbio.com',
                'phone': '+1 (617) 555-2311',
                'company_name': 'Vanguard BioTech Ltd',
                'city': 'Boston',
                'tax_number': 'US-MA-445566',
                'credit_limit': Decimal('50000.00'),
                'current_balance': Decimal('0.00'),
            }
        )

        # 9. Suppliers
        s1, _ = Supplier.objects.get_or_create(
            business=business, company_name='Global Silicon Distribution Corp',
            defaults={
                'contact_person': 'Robert Vance',
                'email': 'orders@globalsilicon.com',
                'phone': '+1 (408) 555-1020',
                'city': 'San Jose',
                'current_balance': Decimal('12500.00'),
            }
        )

        # 10. Completed Sales & POS Invoices
        sale1, _ = Sale.objects.get_or_create(
            business=business, invoice_number='INV-2026-001',
            defaults={
                'customer': c1,
                'warehouse': wh_main,
                'subtotal': Decimal('10730.00'),
                'tax_amount': Decimal('912.05'),
                'total_amount': Decimal('11642.05'),
                'paid_amount': Decimal('11642.05'),
                'status': 'completed',
                'payment_status': 'paid',
                'created_by': sales_user,
            }
        )
        if not SaleItem.objects.filter(sale=sale1).exists():
            SaleItem.objects.create(sale=sale1, product=created_prods[0], quantity=2, unit_price=created_prods[0].selling_price, tax_rate=Decimal('8.50'), tax_amount=Decimal('491.30'), total_amount=Decimal('6271.30'))
            SaleItem.objects.create(sale=sale1, product=created_prods[1], quantity=1, unit_price=created_prods[1].selling_price, tax_rate=Decimal('8.50'), tax_amount=Decimal('420.75'), total_amount=Decimal('5370.75'))
            SalePayment.objects.create(sale=sale1, amount=Decimal('11642.05'), payment_method='card', reference_number='TX-AUTH-98124', created_by=sales_user)

        # 11. Chart of Accounts & Operating Expenses
        acc_bank, _ = Account.objects.get_or_create(
            business=business, code='1010',
            defaults={'name': 'JPMorgan Corporate Operating Account', 'account_type': 'asset', 'opening_balance': Decimal('248500.00'), 'current_balance': Decimal('248500.00')}
        )
        acc_sales, _ = Account.objects.get_or_create(
            business=business, code='4010',
            defaults={'name': 'Hardware Wholesale Sales Revenue', 'account_type': 'income', 'opening_balance': Decimal('0.00'), 'current_balance': Decimal('11642.05')}
        )

        exp_cat_rent, _ = ExpenseCategory.objects.get_or_create(business=business, name='Commercial Facility Rent & Warehouse Lease')
        exp_cat_util, _ = ExpenseCategory.objects.get_or_create(business=business, name='High-Speed Dedicated Fiber & Cloud Hosting')

        Expense.objects.get_or_create(
            business=business, title='November Lexington Ave Logistics Lease',
            defaults={
                'account': acc_bank,
                'category': exp_cat_rent,
                'amount': Decimal('4800.00'),
                'expense_date': timezone.now().date(),
                'payment_method': 'bank',
                'created_by': owner,
            }
        )
        Expense.objects.get_or_create(
            business=business, title='Enterprise AWS & Tier-1 Internet Uplink',
            defaults={
                'account': acc_bank,
                'category': exp_cat_util,
                'amount': Decimal('1250.00'),
                'expense_date': timezone.now().date(),
                'payment_method': 'card',
                'created_by': manager,
            }
        )

        # 12. Support Ticket & Audit Event
        SupportTicket.objects.get_or_create(
            business=business, ticket_number='TC-TKT-1001',
            defaults={
                'user': owner,
                'subject': 'Enterprise Multi-Branch Stock Rebalancing Assistance',
                'category': 'technical',
                'priority': 'medium',
                'status': 'resolved',
                'description': 'Requesting technical review of automated inter-warehouse replenishment workflows.'
            }
        )

        log_audit_event(
            business=business,
            user=owner,
            action='create',
            module='system',
            description='Initialized enterprise demo dataset for Apex Global Trading Ltd.',
            ip_address='127.0.0.1'
        )

        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(self.style.SUCCESS("TRADECORE ENTERPRISE DEMO SEEDED SUCCESSFULLY!"))
        self.stdout.write(self.style.SUCCESS("=" * 60))
        self.stdout.write(f"Business Tenant: {business.name} ({business.slug})")
        self.stdout.write("Credentials:")
        self.stdout.write("  - Super Admin & Owner: admin@apexglobal.com / ApexTrade2026!")
        self.stdout.write("  - Branch Manager:     manager@apexglobal.com / ApexTrade2026!")
        self.stdout.write("  - Sales Staff:        sales@apexglobal.com   / ApexTrade2026!")
        self.stdout.write(self.style.SUCCESS("=" * 60))
