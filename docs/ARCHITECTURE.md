# TRADECORE System Architecture

## Architectural Principles

1. **Modular Django Structure**:
   Each business capability is encapsulated in a dedicated Django app under `apps/`:
   - `accounts`: User profiles, authentication, security sessions.
   - `businesses`: Multi-tenant business entities, onboarding, memberships.
   - `products`: Product catalogue, categories, SKU, variants.
   - `inventory`: Warehouses, multi-location stock, auditable stock movements.
   - `sales`: Point of sale, orders, payments, invoices, returns.
   - `purchases`: Supplier procurement, purchase orders, receiving.
   - `finance`: Chart of accounts, expenses, ledger transactions.
   - `reports`: Dynamic business analytics, PDF and Excel exports.
   - `subscriptions`: SaaS tiers, plan limits, feature flags.
   - `api`: Django REST Framework endpoints.

2. **Tenant Scoping Flow**:
   ```
   HTTP Request -> Security Middleware -> TenantMiddleware (resolves active business) -> View -> Service Layer (filters by business) -> Response
   ```

3. **Data Integrity**:
   - All financial operations wrapped in `transaction.atomic()`.
   - Stock ledger creates immutable `StockMovement` entries for every in/out operation.
