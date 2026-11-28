# TRADECORE — Enterprise Business Management SaaS Platform

> **One Platform. Every Business.**

TRADECORE is a unified, multi-tenant enterprise business operating platform built with Python, Django, PostgreSQL, Bootstrap 5, and Chart.js.

---

## Key Features

- **Multi-Tenant SaaS Architecture**: Application and ORM-level tenant isolation ensuring absolute data privacy.
- **Enterprise Point of Sale (POS)**: Barcode scanning, multi-tender split payments (Cash, Card, Bank), and receipt printing.
- **Multi-Warehouse Inventory Control**: Inter-branch transfers, automated stock alerts, and immutable stock movement ledger.
- **Double-Entry Financial Accounting**: Automated Chart of Accounts, P&L, Cash Flow, Accounts Receivable, and Payables.
- **Procurement & Vendor Management**: Supplier directories, Purchase Orders (PO), and goods receiving workflows.
- **Granular Role-Based Access Control (RBAC)**: 8 distinct roles from Platform Super Admin to Cashier/Employee.
- **Comprehensive Document & Report Generation**: PDF invoices and Excel/CSV exports using ReportLab and openpyxl.
- **RESTful API**: Standardized JSON API powered by Django REST Framework.

---

## Technology Stack

- **Backend**: Python 3.14+, Django 6+, Django REST Framework, Django ORM
- **Frontend**: HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons, Chart.js
- **Database**: PostgreSQL (Production), SQLite (Development & Local CI)
- **Reporting**: ReportLab (PDF), openpyxl (Excel)
- **Security**: PBKDF2/Argon2 password hashing, CSRF protection, tenant isolation middleware

---

## Quickstart (Local Development)

1. **Clone the repository:**
   ```bash
   git clone https://github.com/syedmuhammadsaim/TRADECORE.git
   cd TRADECORE
   ```

2. **Configure environment:**
   ```bash
   copy .env.example .env
   ```

3. **Install dependencies:**
   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Run migrations:**
   ```bash
   python manage.py makemigrations accounts businesses
   python manage.py migrate
   ```

5. **Start the development server:**
   ```bash
   python manage.py runserver
   ```
   Visit `http://127.0.0.1:8000` to access the marketing portal and platform.

---

## Branch Strategy & Workflow

- `main`: Production-ready, verified releases only.
- `develop`: Primary integration branch.
- `feature/*`: Dedicated branches for specific modules.

---

## License

Proprietary enterprise software. Copyright (c) 2026 TRADECORE SaaS Technologies Inc. All rights reserved.
