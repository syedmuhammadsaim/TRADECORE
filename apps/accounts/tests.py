from datetime import timedelta
from decimal import Decimal
from django.core.management import call_command
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User, LoginHistory
from apps.accounts.totp import generate_totp_secret, get_totp_token
from apps.businesses.models import Business, BusinessMembership
from apps.subscriptions.models import Plan, Subscription, SubscriptionInvoice, BackgroundJobLog


class Phase5SecurityBillingMonitoringTestSuite(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='super@sec.test', password='Password123!', first_name='Super', last_name='Admin'
        )
        self.business = Business.objects.create(name='Sec Corp', business_type='retail', email='sec@corp.test')
        BusinessMembership.objects.create(user=self.admin, business=self.business, role='owner', is_owner=True)
        self.client = Client()

    def test_login_history_and_totp_2fa_flow(self):
        # Failed login recorded
        self.client.post(reverse('accounts:login'), {'email': 'super@sec.test', 'password': 'WrongPassword'})
        self.assertTrue(LoginHistory.objects.filter(email_attempted='super@sec.test', status='failed').exists())

        # Enable 2FA on user
        self.client.force_login(self.admin)
        self.client.get(reverse('accounts:security'))
        self.admin.refresh_from_db()
        secret = self.admin.totp_secret
        self.assertTrue(len(secret) > 10)

        code = get_totp_token(secret)
        self.client.post(reverse('accounts:security'), {'action': 'enable_2fa', 'totp_code': code})
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_2fa_enabled)
        self.assertEqual(len(self.admin.backup_codes), 6)

        # Logout and login again -> redirected to 2FA verification
        self.client.logout()
        resp = self.client.post(reverse('accounts:login'), {'email': 'super@sec.test', 'password': 'Password123!'})
        self.assertRedirects(resp, reverse('accounts:verify_2fa'))

        # Verify 2FA with valid TOTP
        resp2 = self.client.post(reverse('accounts:verify_2fa'), {'code': get_totp_token(secret)})
        self.assertEqual(resp2.status_code, 302)
        self.assertTrue(LoginHistory.objects.filter(user=self.admin, status='success').exists())

    def test_subscription_automation_and_system_health_dashboard(self):
        plan = Plan.objects.create(name='Pro', slug='pro-test', price_monthly=Decimal('49.00'), price_yearly=Decimal('490.00'))
        sub = Subscription.objects.create(
            business=self.business, plan=plan, status='active', billing_cycle='monthly',
            end_date=timezone.now() - timedelta(days=1), auto_renew=True
        )
        call_command('process_subscriptions')
        sub.refresh_from_db()
        self.assertTrue(sub.end_date > timezone.now())
        self.assertTrue(SubscriptionInvoice.objects.filter(business=self.business).exists())
        self.assertTrue(BackgroundJobLog.objects.filter(job_name='process_subscriptions', status='success').exists())

        self.client.force_login(self.admin)
        health_resp = self.client.get(reverse('subscriptions:platform_health'))
        self.assertEqual(health_resp.status_code, 200)
