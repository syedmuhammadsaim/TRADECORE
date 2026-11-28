from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.finance.models import Account, Expense, ExpenseCategory, FinancialTransaction

class FinanceAndAccountingTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='accountant@tradecore.io',
            password='Password123!',
            first_name='Head',
            last_name='Accountant'
        )
        self.business = Business.objects.create(name='Acme Financial Tenant')
        self.membership = BusinessMembership.objects.create(
            user=self.user,
            business=self.business,
            role='accountant',
            is_active=True
        )
        self.account = Account.objects.create(
            business=self.business,
            code='1010',
            name='Primary Operating Cash',
            account_type='asset',
            opening_balance=Decimal('1000.00'),
            current_balance=Decimal('1000.00')
        )
        self.category = ExpenseCategory.objects.create(
            business=self.business,
            name='Facility Rent'
        )
        self.client = Client()
        self.client.login(email='accountant@tradecore.io', password='Password123!')
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

    def test_record_expense_updates_balance_and_creates_transaction(self):
        response = self.client.post(reverse('finance:expense_create'), {
            'title': 'Monthly Office Space Lease',
            'category': str(self.category.id),
            'account': str(self.account.id),
            'amount': 350.00,
            'expense_date': '2026-11-28',
            'payment_method': 'cash',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        # 1. Verify expense record
        expense = Expense.objects.filter(business=self.business).first()
        self.assertIsNotNone(expense)
        self.assertEqual(expense.amount, Decimal('350.00'))

        # 2. Verify account balance decremented (1000 - 350 = 650)
        self.account.refresh_from_db()
        self.assertEqual(self.account.current_balance, Decimal('650.00'))

        # 3. Verify transaction entry
        txn = FinancialTransaction.objects.filter(business=self.business, transaction_type='expense').first()
        self.assertIsNotNone(txn)
        self.assertEqual(txn.amount, Decimal('350.00'))
        self.assertEqual(txn.from_account, self.account)

    def test_profit_and_loss_view(self):
        response = self.client.get(reverse('finance:pnl'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Profit & Loss Statement')
