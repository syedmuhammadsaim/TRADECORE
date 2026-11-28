from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.employees.models import EmployeeProfile, Department

class EmployeesTestCase(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='owner@company.io',
            password='Password123!',
            first_name='Business',
            last_name='Owner'
        )
        self.business = Business.objects.create(name='Enterprise Company')
        self.membership = BusinessMembership.objects.create(
            user=self.owner,
            business=self.business,
            role='owner',
            is_active=True
        )
        self.client = Client()
        self.client.login(email='owner@company.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_create_employee_with_role(self):
        response = self.client.post(reverse('employees:create'), {
            'first_name': 'David',
            'last_name': 'Staff',
            'email': 'david.staff@company.io',
            'phone': '+15554321',
            'role': 'sales_staff',
            'designation': 'Senior Cashier',
            'salary': 3200.00,
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        user = User.objects.filter(email='david.staff@company.io').first()
        self.assertIsNotNone(user)
        membership = BusinessMembership.objects.filter(user=user, business=self.business).first()
        self.assertIsNotNone(membership)
        self.assertEqual(membership.role, 'sales_staff')
