from decimal import Decimal
from datetime import date
from django.test import TestCase, Client
from django.urls import reverse

from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.employees.models import Department, EmployeeProfile, Attendance, LeaveRequest, PayrollRun, SalaryStructure


class Phase4HRReportsTestSuite(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='hr@corp.test', password='Password123!', first_name='HR', last_name='Director'
        )
        self.business = Business.objects.create(name='HR Corp', business_type='retail', email='hr@corp.test')
        BusinessMembership.objects.create(user=self.owner, business=self.business, role='owner', is_owner=True)
        self.dept = Department.objects.create(business=self.business, name='Operations')
        self.emp = EmployeeProfile.objects.create(
            business=self.business, user=self.owner, employee_id='EMP-001',
            department=self.dept, designation='Director', salary=Decimal('5000.00')
        )
        self.client = Client()
        self.client.force_login(self.owner)

    def test_attendance_leaves_shifts_and_payroll(self):
        # Attendance check-in & check-out
        self.client.post(reverse('employees:attendance'), {'employee_id': self.emp.id, 'action': 'check_in', 'status': 'present'})
        self.client.post(reverse('employees:attendance'), {'employee_id': self.emp.id, 'action': 'check_out'})
        att = Attendance.objects.get(employee=self.emp, date=date.today())
        self.assertIsNotNone(att.check_in)
        self.assertIsNotNone(att.check_out)

        # Leave request & approval
        self.client.post(reverse('employees:leaves'), {
            'employee': self.emp.id, 'leave_type': 'annual',
            'start_date': '2026-12-10', 'end_date': '2026-12-12', 'reason': 'Vacation'
        })
        lr = LeaveRequest.objects.first()
        self.client.post(reverse('employees:leave_decision', args=[lr.id]), {'decision': 'approved'})
        lr.refresh_from_db()
        self.assertEqual(lr.status, 'approved')

        # Salary structure & payroll run
        self.client.post(reverse('employees:payroll'), {
            'action': 'salary_structure', 'employee': self.emp.id,
            'basic_salary': '4000.00', 'housing_allowance': '1000.00',
            'transport_allowance': '500.00', 'tax_deduction': '250.00'
        })
        self.assertEqual(SalaryStructure.objects.get(employee=self.emp).net_salary, Decimal('5250.00'))

        self.client.post(reverse('employees:payroll'), {'action': 'run_payroll', 'month': '2026-12'})
        run = PayrollRun.objects.get(month='2026-12')
        self.assertEqual(run.total_net, Decimal('5250.00'))

    def test_analytics_hub_and_exports(self):
        self.assertEqual(self.client.get(reverse('employees:performance')).status_code, 200)
        self.assertEqual(self.client.get(reverse('reports:analytics')).status_code, 200)
        self.assertEqual(self.client.get(reverse('reports:analytics') + '?export=csv').status_code, 200)
        self.assertEqual(self.client.get(reverse('reports:analytics') + '?export=xlsx').status_code, 200)
        self.assertEqual(self.client.get(reverse('reports:analytics') + '?export=pdf').status_code, 200)
