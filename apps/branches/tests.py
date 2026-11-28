from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.branches.models import Branch

class BranchesTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='admin@branchcorp.io',
            password='Password123!',
            first_name='Branch',
            last_name='Admin'
        )
        self.business = Business.objects.create(name='Branch Corp')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='admin',
            is_active=True
        )
        self.client = Client()
        self.client.login(email='admin@branchcorp.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_create_branch(self):
        response = self.client.post(reverse('branches:create'), {
            'name': 'North District Storefront',
            'code': 'BR-NORTH',
            'city': 'Chicago',
            'is_main': True,
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        branch = Branch.objects.filter(code='BR-NORTH', business=self.business).first()
        self.assertIsNotNone(branch)
        self.assertTrue(branch.is_main)
