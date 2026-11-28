# TRADECORE — Enterprise Business Management SaaS Platform

> **One Platform. Every Business.**  
> *Official Repository: [syedmuhammadsaim/TRADECORE](https://github.com/syedmuhammadsaim/TRADECORE.git)*

---

## 1. Executive Overview

**TRADECORE** is a commercial-grade, multi-tenant enterprise business operating SaaS platform engineered in Python and Django. Designed for high-volume retail stores, wholesale distributors, supermarkets, manufacturing centers, and trading companies, TRADECORE consolidates mission-critical operations into a single performant, auditable system.

Unlike generic dashboards or template kits, TRADECORE implements genuine commercial architecture:
- **Strict Multi-Tenant Isolation**: Tenant filtering enforced at both the ORM manager and application middleware layers. Cross-tenant leakage is architecturally impossible and verified via automated test suites.
- **Auditable Stock Movement Ledger**: Every sale, purchase order receipt, adjustment, and inter-warehouse transfer writes an immutable record to the inventory ledger.
- **Double-Entry Financial Accounting**: Chart of accounts, automated real-time Profit & Loss (P&L) statements, and live accounts receivable/payable tracking with decimal precision.
- **High-Speed Point of Sale (POS)**: Touch and barcode-optimized cashier interface supporting split tenders (Cash, Card, Bank Wire), stock verification, and instant receipt generation.
- **Platform Super Admin & SaaS Tiering**: Integrated resource quota gauges (Users, Products, Branches, Warehouses), self-service tier upgrades, and platform-wide tenant management.
- **RESTful API & Integration Engine**: Full Django REST Framework API with tenant scoping for external clients, barcode terminals, and integrations.

---

## 2. Technology Stack

- **Backend Framework**: Python 3.14+, Django 6.1+, Django REST Framework (DRF)
- **Database**: PostgreSQL (Production) / SQLite (Development & Local Test Runner)
- **Frontend & UI/UX**: HTML5, Modern CSS3 (`static/css/tradecore.css`), Vanilla JavaScript (`static/js/tradecore.js`), Bootstrap 5.3, Bootstrap Icons, Chart.js
- **Document & Data Generation**: ReportLab (Vector PDF Invoices & Reports), openpyxl (Streaming Excel Spreadsheets)
- **Security & RBAC**: Custom User model with email authentication, brute-force lockout protection, CSRF enforcement, and 8-tier role permissions

---

## 3. Platform Modules & Capabilities

| Module | Description |
| :--- | :--- |
| **Public Portal & Landing** | 12 responsive marketing pages (Home, Features, Solutions, Industries, Pricing, About, Contact, Help Centre, FAQs, Privacy, Terms, Cookies). |
| **Authentication & RBAC** | Custom User model, session protection, password reset flow, and role-based permissions (`@role_required`). |
| **Multi-Tenancy & Onboarding** | Self-service company onboarding wizard, business preferences (currency, tax, fiscal year), and tenant switching. |
| **Products & Catalog** | Multi-category hierarchy, SKU and barcode generation, unit definitions, and low-stock alerts. |
| **Inventory & Warehouses** | Multi-warehouse stock tracking, inter-branch transfers, damaged goods write-offs, and stock ledgers. |
| **Point of Sale (POS)** | Barcode search, cart management, split payment checkout, and printable receipts. |
| **Procurement & Payables** | Supplier directory, purchase orders, receiving workflows, and vendor balance tracking. |
| **Finance & Accounting** | Chart of accounts (Asset, Liability, Equity, Income, Expense), operational expense logging, and P&L statements. |
| **Branches & HR** | Multi-branch location directory, department management, and employee profile directory. |
| **Analytics & Reporting** | Live business dashboard, sales reports with date range presets, inventory valuation, and PDF/Excel exporters. |
| **Subscriptions & Billing** | SaaS pricing plans (Free, Growth Pro, Enterprise Scale), quota usage meters, invoices, and Platform Super Admin. |
| **RESTful API** | Authenticated DRF endpoints for products, customers, suppliers, warehouses, and sales. |
| **Audit Logs & Support** | Immutable chronological activity trail, SLA support ticket desk with discussion threads. |

---

## 4. Quickstart (Local Development)

### Prerequisites
- Python 3.11+ (Python 3.14 recommended)
- Git

### 1. Clone & Set Up Environment
```bash
git clone https://github.com/syedmuhammadsaim/TRADECORE.git
cd TRADECORE
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Environment Configuration
```bash
copy .env.example .env
```

### 3. Run Database Migrations
```bash
python manage.py migrate
```

### 4. Seed Enterprise Demo Dataset
Populate an out-of-the-box company (**Apex Global Trading Ltd**) with realistic products, inventory, customers, suppliers, POS transactions, chart of accounts, and subscription:
```bash
python manage.py seed_demo
```

### 5. Launch Development Server
```bash
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your browser.

---

## 5. Demo Credentials

| Role | Email | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Super Admin & Owner** | `admin@apexglobal.com` | `ApexTrade2026!` | Platform Admin & Business Owner (Full Access) |
| **Branch Manager** | `manager@apexglobal.com` | `ApexTrade2026!` | Store & Warehouse Operations, Stock Transfers |
| **Sales Staff** | `sales@apexglobal.com` | `ApexTrade2026!` | Point of Sale (POS), Invoicing, Customer Lookup |

---

## 6. Automated Testing & Verification

Run the full automated test suite covering all modules:
```bash
python manage.py test apps.subscriptions.tests apps.api.tests apps.audit.tests apps.support.tests
```

Run deployment safety check:
```bash
python manage.py check --deploy
```

---

## 7. Database Backup & Restore

Create an instant timestamped snapshot of the local database:
```bash
python scripts/backup.py
```

Restore from a backup snapshot:
```bash
python scripts/restore.py <backup_filename.sqlite3>
```

---

## 8. License & Attribution

Designed and developed for **TRADECORE** Enterprise Business SaaS.  
Engineered with Python and Django. All rights reserved.
