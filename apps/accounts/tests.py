from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership

class AuthenticationAndRBACTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='owner@tradecore.io',
            password='SecurePassword123!',
            first_name='Admin',
            last_name='Owner',
            phone='+1234567890'
        )
        self.business = Business.objects.create(
            name='Acme Global Corporation',
            business_type='retail'
        )
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='owner',
            is_owner=True
        )

    def test_user_registration_success(self):
        response = self.client.post(reverse('accounts:register'), {
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane.doe@company.com',
            'phone': '+1987654321',
            'password': 'StrongPassword2026!',
            'confirm_password': 'StrongPassword2026!',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        new_user = User.objects.filter(email='jane.doe@company.com').first()
        self.assertIsNotNone(new_user)
        self.assertTrue(new_user.check_password('StrongPassword2026!'))

    def test_duplicate_email_registration_fails(self):
        response = self.client.post(reverse('accounts:register'), {
            'first_name': 'Duplicate',
            'last_name': 'User',
            'email': 'owner@tradecore.io',
            'phone': '+1987654321',
            'password': 'StrongPassword2026!',
            'confirm_password': 'StrongPassword2026!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'email', 'An account with this email address already exists.')

    def test_login_success(self):
        response = self.client.post(reverse('accounts:login'), {
            'email': 'owner@tradecore.io',
            'password': 'SecurePassword123!',
            'remember_me': True,
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('_auth_user_id', self.client.session)

    def test_login_failure_increments_attempts(self):
        self.client.post(reverse('accounts:login'), {
            'email': 'owner@tradecore.io',
            'password': 'WrongPassword!',
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.failed_login_attempts, 1)

    def test_logout(self):
        self.client.login(email='owner@tradecore.io', password='SecurePassword123!')
        response = self.client.get(reverse('accounts:logout'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_password_reset_flow(self):
        # 1. Request reset
        response = self.client.post(reverse('accounts:forgot_password'), {
            'email': 'owner@tradecore.io',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        # 2. Reset with generated token
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        reset_url = reverse('accounts:reset_password', kwargs={'uidb64': uid, 'token': token})
        
        reset_response = self.client.post(reset_url, {
            'new_password': 'BrandNewPassword2026!',
            'confirm_password': 'BrandNewPassword2026!',
        }, follow=True)
        self.assertEqual(reset_response.status_code, 200)

        # 3. Verify user can log in with new password
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('BrandNewPassword2026!'))
