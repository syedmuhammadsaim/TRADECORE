# TRADECORE Security Protocols

1. **Authentication & Session Safety**:
   - Cryptographic password hashing using PBKDF2 with SHA-256 (Django default).
   - Rate limiting on authentication endpoints to prevent brute-force attacks.
   - Secure HTTPOnly cookies for session tokens.

2. **Tenant Isolation Enforcement**:
   - No business user can view or alter entities belonging to another business.
   - Every service method accepts a tenant context parameter and verifies ownership.

3. **Data Protection**:
   - SQL injection prevention via Django ORM parameterized queries.
   - Full Cross-Site Scripting (XSS) output escaping in Django templates.
   - CSRF validation tokens required on all non-idempotent HTTP methods.
