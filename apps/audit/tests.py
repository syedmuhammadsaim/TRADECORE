from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.audit.models import AuditLog
from apps.audit.services import log_audit_event

class AuditLogTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='auditor@tradecore.io',
            password='AuditPassword123!',
            first_name='Auditor'
        )
        self.business = Business.objects.create(name='Audit Test Corp', slug='audit-corp')
        BusinessMembership.objects.create(user=self.user, business=self.business, role='owner', is_owner=True)

    def test_log_audit_event_creation(self):
        log = log_audit_event(
            business=self.business,
            user=self.user,
            action='create',
            module='products',
            description='Created new product SKU-TEST-01',
            ip_address='127.0.0.1'
        )
        self.assertIsNotNone(log)
        self.assertEqual(log.business, self.business)
        self.assertEqual(log.module, 'products')
        self.assertEqual(log.action, 'create')
        self.assertEqual(AuditLog.objects.filter(business=self.business).count(), 1)

    def test_audit_log_list_view(self):
        log_audit_event(
            business=self.business,
            user=self.user,
            action='login',
            module='auth',
            description='User login successful'
        )

        self.client.force_login(self.user)
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

        response = self.client.get(reverse('audit:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Audit Trail & Compliance Ledger')
        self.assertContains(response, 'User login successful')
