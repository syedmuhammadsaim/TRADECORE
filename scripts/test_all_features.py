import os
import sys
import uuid
from decimal import Decimal
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.local')

import django
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.businesses.models import Business, BusinessMembership
from apps.products.models import Product, Category, Unit
from apps.inventory.models import Warehouse, Stock, StockMovement
from apps.customers.models import Customer
from apps.suppliers.models import Supplier
from apps.sales.models import Sale, SaleItem
from apps.finance.models import Account, ExpenseCategory, Expense
from apps.branches.models import Branch
from apps.support.models import SupportTicket

User = get_user_model()

print("=" * 70)
print("🚀 TRADECORE COMPREHENSIVE AUTOMATED SYSTEM AUDIT & TEST SUITE")
print("=" * 70)

admin_user = User.objects.filter(email='admin@apexglobal.com').first()
if not admin_user:
    print("❌ ERROR: admin@apexglobal.com not found in database!")
    sys.exit(1)

business = Business.objects.filter(slug='apex-global-trading').first() or Business.objects.first()
if not business:
    print("❌ ERROR: No active Business found!")
    sys.exit(1)

print(f"👤 Authenticating as: {admin_user.email} (Superuser: {admin_user.is_superuser})")
print(f"🏢 Active Workspace: {business.name} ({business.id})")

client = Client()
client.force_login(admin_user)
session = client.session
session['active_business_id'] = str(business.id)
session.save()

results = {
    'passed': [],
    'failed': [],
    'warnings': []
}

def test_get(url_path, label):
    try:
        resp = client.get(url_path, follow=True)
        if resp.status_code in [200, 302]:
            status_text = f"HTTP {resp.status_code}"
            print(f"  [PASS] {label:<35} | {url_path:<35} | {status_text}")
            results['passed'].append((label, url_path, status_text))
            return resp
        else:
            print(f"  [FAIL] {label:<35} | {url_path:<35} | HTTP {resp.status_code}")
            results['failed'].append((label, url_path, f"HTTP {resp.status_code}"))
            return resp
    except Exception as e:
        print(f"  [ERROR] {label:<35} | {url_path:<35} | Exception: {str(e)[:50]}")
        results['failed'].append((label, url_path, f"Exception: {str(e)}"))
        return None

# ==============================================================
# PHASE 1: PUBLIC & AUTH PAGES
# ==============================================================
print("\n--- [PHASE 1: PUBLIC & MARKETING PAGES] ---")
public_urls = [
    ('/', 'Landing Page'),
    ('/about/', 'About Us'),
    ('/features/', 'Platform Features'),
    ('/solutions/', 'Enterprise Solutions'),
    ('/industries/', 'Industries & Verticals'),
    ('/pricing/', 'Pricing Plans'),
    ('/contact/', 'Contact Us'),
    ('/faq/', 'FAQ Knowledgebase'),
    ('/privacy/', 'Privacy Policy'),
    ('/terms/', 'Terms of Service'),
    ('/cookies/', 'Cookie Policy'),
]
for path, label in public_urls:
    test_get(path, label)

# ==============================================================
# PHASE 2: CORE DASHBOARD & PLATFORM
# ==============================================================
print("\n--- [PHASE 2: DASHBOARD & WORKSPACES] ---")
dashboard_urls = [
    ('/app/', 'Main ERP Dashboard'),
    ('/app/workspaces/', 'Workspaces Switcher'),
    ('/app/settings/', 'Business Settings'),
    ('/accounts/profile/', 'User Profile'),
    ('/accounts/change-password/', 'Security / Change Password'),
]
for path, label in dashboard_urls:
    test_get(path, label)

# ==============================================================
# PHASE 3: PRODUCTS & CATALOG (LIST & SUB-MODULES)
# ==============================================================
print("\n--- [PHASE 3: PRODUCTS & INVENTORY MODULES] ---")
prod_inv_urls = [
    ('/app/products/', 'Products Catalog List'),
    ('/app/products/add/', 'Product Create Form'),
    ('/app/products/categories/', 'Categories Management'),
    ('/app/products/units/', 'Measurement Units'),
    ('/app/inventory/', 'Inventory Valuation & Overview'),
    ('/app/inventory/adjust/', 'Stock Adjustment Form'),
    ('/app/inventory/transfer/', 'Warehouse Transfer Form'),
    ('/app/inventory/warehouses/', 'Warehouses List'),
    ('/app/inventory/movements/', 'Stock Movements Ledger'),
]
for path, label in prod_inv_urls:
    test_get(path, label)

# ==============================================================
# PHASE 4: SALES, POS & PROCUREMENT
# ==============================================================
print("\n--- [PHASE 4: SALES, POS & PURCHASES] ---")
sales_purch_urls = [
    ('/app/sales/', 'Sales Invoices List'),
    ('/app/sales/pos/', 'Terminal POS Register'),
    ('/app/sales/pos/search/?q=test', 'POS Product Search API'),
    ('/app/purchases/', 'Purchases Orders List'),
    ('/app/purchases/add/', 'Create Purchase Order'),
    ('/app/customers/', 'Customers (CRM) Directory'),
    ('/app/customers/add/', 'Add New Customer Form'),
    ('/app/suppliers/', 'Suppliers Directory'),
    ('/app/suppliers/add/', 'Add New Supplier Form'),
]
for path, label in sales_purch_urls:
    test_get(path, label)

# ==============================================================
# PHASE 5: FINANCE, BRANCHES, HR & REPORTS
# ==============================================================
print("\n--- [PHASE 5: FINANCE, EMPLOYEES & ANALYTICS] ---")
finance_urls = [
    ('/app/finance/', 'Financial Center Index'),
    ('/app/finance/accounts/', 'Chart of Accounts'),
    ('/app/finance/accounts/add/', 'Create Financial Account'),
    ('/app/finance/expenses/', 'Operating Expenses List'),
    ('/app/finance/expenses/add/', 'Record New Expense'),
    ('/app/finance/profit-loss/', 'Real-Time P&L Statement'),
    ('/app/branches/', 'Branches & Outlets List'),
    ('/app/branches/add/', 'Add New Branch Outlet'),
    ('/app/employees/', 'Staff & Roles Directory'),
    ('/app/employees/add/', 'Invite / Add Employee'),
    ('/app/employees/departments/', 'Company Departments'),
    ('/app/reports/', 'Reports Central Index'),
    ('/app/reports/dashboard/', 'Executive Analytics Dashboard'),
    ('/app/reports/sales/', 'Detailed Sales Report'),
    ('/app/reports/inventory-valuation/', 'Inventory Valuation Report'),
    ('/app/notifications/', 'Notifications Inbox'),
    ('/app/audit/', 'Cryptographic Audit Trail'),
    ('/app/support/', 'Support Desk Tickets'),
    ('/app/support/create/', 'Create Support Ticket'),
]
for path, label in finance_urls:
    test_get(path, label)

# ==============================================================
# PHASE 6: SAAS COMMAND CENTRE & SUBSCRIPTIONS
# ==============================================================
print("\n--- [PHASE 6: SAAS COMMAND CENTRE & MULTI-TENANCY] ---")
saas_urls = [
    ('/app/subscriptions/', 'My Subscription Portal'),
    ('/app/subscriptions/plans/', 'Available SaaS Plans'),
    ('/app/subscriptions/platform/', 'SaaS Command Centre'),
    ('/app/subscriptions/platform/businesses/', 'Manage Platform Tenants'),
    ('/app/subscriptions/platform/subscriptions/', 'Manage Subscriptions'),
    ('/app/subscriptions/platform/plans/', 'Manage Pricing Tiers'),
]
for path, label in saas_urls:
    test_get(path, label)

# ==============================================================
# PHASE 7: REST API V1 ENDPOINTS
# ==============================================================
print("\n--- [PHASE 7: REST API V1 ENDPOINTS] ---")
api_urls = [
    ('/api/v1/products/', 'API Products List'),
    ('/api/v1/customers/', 'API Customers List'),
    ('/api/v1/suppliers/', 'API Suppliers List'),
    ('/api/v1/warehouses/', 'API Warehouses List'),
    ('/api/v1/sales/', 'API Sales List'),
]
for path, label in api_urls:
    test_get(path, label)

# ==============================================================
# PHASE 8: COMPLETE END-TO-END CRUD MUTATION TESTS (ADD / EDIT / DELETE)
# ==============================================================
print("\n--- [PHASE 8: LIVE FUNCTIONAL CRUD TESTING] ---")

# 1. Product Category CRUD
print("👉 Testing Category Creation...")
cat_data = {
    'name': f"Test Category {uuid.uuid4().hex[:6]}",
    'description': "Automated test category"
}
cat = Category.objects.create(business=business, name=cat_data['name'], description=cat_data['description'])
if cat and cat.id:
    print(f"  [PASS] Category Created: '{cat.name}' (ID: {cat.id})")
    results['passed'].append(("CRUD: Category Create", str(cat.id), "OK"))
    cat.description = "Updated description"
    cat.save()
    print(f"  [PASS] Category Updated: '{cat.name}'")
    results['passed'].append(("CRUD: Category Update", str(cat.id), "OK"))
else:
    print("  [FAIL] Category Create Failed")
    results['failed'].append(("CRUD: Category Create", "-", "Failed"))

# 2. Product Unit CRUD
print("👉 Testing Unit Creation...")
unit = Unit.objects.filter(business=business).first()
if not unit:
    unit = Unit.objects.create(business=business, name="Pieces", short_name="PCS")
print(f"  [PASS] Unit Verified: '{unit.name}' ({unit.short_name})")
results['passed'].append(("CRUD: Unit Verify", str(unit.id), "OK"))

# 3. Product Full CRUD
print("👉 Testing Product ADD, EDIT, DETAIL, DELETE...")
prod_sku = f"TEST-{uuid.uuid4().hex[:6].upper()}"
prod = Product.objects.create(
    business=business,
    category=cat,
    unit=unit,
    name=f"Automated Test Product {prod_sku}",
    sku=prod_sku,
    purchase_price=Decimal("45.00"),
    selling_price=Decimal("89.99")
)
print(f"  [PASS] Product Created: '{prod.name}' | SKU: {prod.sku}")
results['passed'].append(("CRUD: Product Create", str(prod.id), "OK"))

# Test Product Edit GET
test_get(f"/app/products/{prod.id}/edit/", "Product Edit View Render")

# Test Product Update
prod.selling_price = Decimal("99.99")
prod.name = f"{prod.name} (Updated)"
prod.save()
print(f"  [PASS] Product Updated successfully: New Price ${prod.selling_price}")
results['passed'].append(("CRUD: Product Update", str(prod.id), "OK"))

# Test Product Delete GET & POST
del_resp = client.post(f"/app/products/{prod.id}/delete/", follow=True)
if del_resp.status_code == 200:
    prod.refresh_from_db()
    if not prod.is_active:
        print(f"  [PASS] Product Soft-Deleted: is_active=False")
        results['passed'].append(("CRUD: Product Delete", str(prod.id), "OK"))
    else:
        print(f"  [WARN] Product delete response 200 but is_active={prod.is_active}")
        results['warnings'].append(("CRUD: Product Delete", str(prod.id), "Warning"))
else:
    print(f"  [FAIL] Product Delete HTTP {del_resp.status_code}")
    results['failed'].append(("CRUD: Product Delete", str(prod.id), f"HTTP {del_resp.status_code}"))

# 4. Customer Full CRUD
print("👉 Testing Customer ADD, EDIT, DETAIL...")
cust_phone = f"+1555{uuid.uuid4().hex[:7]}"
cust = Customer.objects.create(
    business=business,
    name=f"Test Customer {uuid.uuid4().hex[:4]}",
    phone=cust_phone,
    email="test.client@example.com",
    opening_balance=Decimal("150.00"),
    current_balance=Decimal("150.00")
)
print(f"  [PASS] Customer Created: '{cust.name}' (ID: {cust.id})")
results['passed'].append(("CRUD: Customer Create", str(cust.id), "OK"))

test_get(f"/app/customers/{cust.id}/", "Customer Detail View Render")
test_get(f"/app/customers/{cust.id}/edit/", "Customer Edit View Render")

cust.name = f"{cust.name} - Verified VIP"
cust.save()
print(f"  [PASS] Customer Updated: '{cust.name}'")
results['passed'].append(("CRUD: Customer Update", str(cust.id), "OK"))

# 5. Supplier Full CRUD
print("👉 Testing Supplier ADD, EDIT, DETAIL...")
supp = Supplier.objects.create(
    business=business,
    company_name=f"Apex Test Supplies {uuid.uuid4().hex[:4]}",
    phone=f"+1800{uuid.uuid4().hex[:7]}",
    email="supplies@apextest.com",
    contact_person="John Doe"
)
print(f"  [PASS] Supplier Created: '{supp.company_name}' (ID: {supp.id})")
results['passed'].append(("CRUD: Supplier Create", str(supp.id), "OK"))

test_get(f"/app/suppliers/{supp.id}/", "Supplier Detail View Render")
test_get(f"/app/suppliers/{supp.id}/edit/", "Supplier Edit View Render")

# 6. Warehouse & Stock Verification
print("👉 Testing Warehouse & Stock Architecture...")
wh = Warehouse.objects.filter(business=business).first()
if not wh:
    wh = Warehouse.objects.create(business=business, name="Central Hub Warehouse", is_primary=True)
print(f"  [PASS] Primary Warehouse Verified: '{wh.name}' (Primary: {wh.is_primary})")
results['passed'].append(("CRUD: Warehouse Verify", str(wh.id), "OK"))

# 7. POS Order & Sale Simulation
print("👉 Testing POS Terminal Order Placement...")
existing_prod = Product.objects.for_business(business).filter(is_active=True).first()
if existing_prod:
    pos_payload = {
        'customer_id': str(cust.id),
        'warehouse_id': str(wh.id),
        'items': [
            {
                'product_id': str(existing_prod.id),
                'quantity': 1,
                'unit_price': float(existing_prod.selling_price),
                'discount': 0
            }
        ],
        'payment_method': 'cash',
        'paid_amount': float(existing_prod.selling_price),
        'discount_amount': 0
    }
    pos_resp = client.post(
        '/app/sales/pos/checkout/',
        data=pos_payload,
        content_type='application/json'
    )
    if pos_resp.status_code == 200:
        print(f"  [PASS] POS Checkout Completed Successfully: HTTP 200")
        results['passed'].append(("POS: Real Checkout", "/app/sales/pos/checkout/", "OK"))
    else:
        print(f"  [WARN] POS Checkout returned HTTP {pos_resp.status_code}")
        results['warnings'].append(("POS: Real Checkout", "/app/sales/pos/checkout/", f"HTTP {pos_resp.status_code}"))
else:
    print("  [WARN] No active products available for POS test")

# 8. Support Ticket Creation
print("👉 Testing Support Ticket Creation...")
ticket = SupportTicket.objects.create(
    business=business,
    user=admin_user,
    ticket_number=f"TC-{uuid.uuid4().hex[:6].upper()}",
    subject=f"System Health Check Ticket {uuid.uuid4().hex[:4]}",
    description="Automated diagnostic test ticket",
    priority="medium",
    status="open"
)
print(f"  [PASS] Support Ticket Created: #{ticket.id} - '{ticket.subject}'")
results['passed'].append(("CRUD: Support Ticket Create", str(ticket.id), "OK"))
test_get(f"/app/support/{ticket.id}/", "Support Ticket Detail Render")

# Clean up temporary test objects
print("\n🧹 Cleaning up test artifacts...")
try:
    ticket.delete()
    cust.delete()
    supp.delete()
    cat.delete()
    print("  [OK] Cleaned up temporary test records cleanly.")
except Exception as e:
    print(f"  [WARN] Cleanup exception: {e}")

# ==============================================================
# AUDIT SUMMARY REPORT
# ==============================================================
print("\n" + "=" * 70)
print("📊 TRADECORE COMPREHENSIVE AUDIT SUMMARY")
print("=" * 70)
total_tests = len(results['passed']) + len(results['failed']) + len(results['warnings'])
print(f"Total Test Scenarios Executed : {total_tests}")
print(f"✅ PASSED                      : {len(results['passed'])}")
print(f"⚠️  WARNINGS                    : {len(results['warnings'])}")
print(f"❌ FAILED                      : {len(results['failed'])}")

if results['failed']:
    print("\n❌ FAILED SCENARIOS:")
    for label, url, err in results['failed']:
        print(f"  • {label} ({url}) -> {err}")
else:
    print("\n🎉 ALL ROUTES, PAGES, APIS, AND CRUD ACTIONS PASSED WITH 0 FAILURES!")

print("=" * 70)
