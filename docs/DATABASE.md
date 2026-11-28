# TRADECORE Database Schema & Design

## Relational Models Overview

1. **Tenant Foundation**:
   - `accounts.User`: Custom user with email authentication and platform admin flags.
   - `businesses.Business`: Core tenant model containing regional settings, tax rates, currency, and slug.
   - `businesses.BusinessMembership`: Relational bridge defining roles and permissions per user per business.

2. **Core Catalog & Inventory**:
   - `products.Product`: Base SKU, barcodes, pricing, and tax configurations.
   - `inventory.Warehouse`: Multiple storage locations per business tenant.
   - `inventory.Stock`: Real-time quantity on hand per product per warehouse.
   - `inventory.StockMovement`: Immutable ledger record for audits.

3. **Transactions & Finance**:
   - `sales.Sale` & `sales.SaleItem`: POS and invoice sales with multiple payment tenders.
   - `purchases.Purchase` & `purchases.PurchaseItem`: Vendor purchases with receiving status.
   - `finance.Account` & `finance.Transaction`: Double-entry accounting records.
