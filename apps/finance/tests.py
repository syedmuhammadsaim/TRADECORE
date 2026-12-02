from decimal import Decimal
from datetime import date
from django.test import TestCase, Client
from django.urls import reverse

from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.finance.models import (
    Account, FiscalYear, JournalEntry, JournalEntryLine,
    BankReconciliation, CostCenter, TaxRate
)


class Phase3AccountingFinanceTestSuite(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='cfo@ledger.test', password='Password123!', first_name='CFO', last_name='Admin'
        )
        self.business = Business.objects.create(name='Ledger Corp', business_type='services', email='cfo@ledger.test')
        BusinessMembership.objects.create(user=self.owner, business=self.business, role='owner', is_owner=True)

        self.cash = Account.objects.create(
            business=self.business, code='1010', name='Cash', account_type='asset',
            opening_balance=Decimal('1000.00'), current_balance=Decimal('1000.00')
        )
        self.capital = Account.objects.create(
            business=self.business, code='3010', name='Owner Equity', account_type='equity',
            opening_balance=Decimal('1000.00'), current_balance=Decimal('1000.00')
        )
        self.revenue = Account.objects.create(
            business=self.business, code='4010', name='Service Revenue', account_type='income',
            opening_balance=Decimal('0.00'), current_balance=Decimal('0.00')
        )
        self.client = Client()
        self.client.force_login(self.owner)

    def test_double_entry_journal_posting_and_immutability(self):
        je = JournalEntry.objects.create(
            business=self.business, entry_number='JE-TEST-1',
            entry_date=date.today(), description='Consulting receipt', created_by=self.owner
        )
        JournalEntryLine.objects.create(journal_entry=je, account=self.cash, debit=Decimal('500.00'), credit=Decimal('0.00'))
        JournalEntryLine.objects.create(journal_entry=je, account=self.revenue, debit=Decimal('0.00'), credit=Decimal('500.00'))

        je.post(self.owner)
        self.cash.refresh_from_db()
        self.revenue.refresh_from_db()
        self.assertEqual(self.cash.current_balance, Decimal('1500.00'))
        self.assertEqual(self.revenue.current_balance, Decimal('500.00'))

        # Posted journal cannot be re-posted
        with self.assertRaises(ValueError):
            je.post(self.owner)

    def test_unbalanced_journal_and_closed_period_rejected(self):
        unbalanced = JournalEntry.objects.create(
            business=self.business, entry_number='JE-BAD-1', entry_date=date.today(), created_by=self.owner
        )
        JournalEntryLine.objects.create(journal_entry=unbalanced, account=self.cash, debit=Decimal('100.00'), credit=Decimal('0.00'))
        JournalEntryLine.objects.create(journal_entry=unbalanced, account=self.revenue, debit=Decimal('0.00'), credit=Decimal('90.00'))

        with self.assertRaises(ValueError):
            unbalanced.post(self.owner)

        # Closed fiscal year lock
        fy = FiscalYear.objects.create(
            business=self.business, name='FY-LOCKED',
            start_date=date(2020, 1, 1), end_date=date(2020, 12, 31), is_closed=True
        )
        locked_je = JournalEntry.objects.create(
            business=self.business, entry_number='JE-LOCK-1', entry_date=date(2020, 6, 15), created_by=self.owner
        )
        JournalEntryLine.objects.create(journal_entry=locked_je, account=self.cash, debit=Decimal('50.00'), credit=Decimal('0.00'))
        JournalEntryLine.objects.create(journal_entry=locked_je, account=self.revenue, debit=Decimal('0.00'), credit=Decimal('50.00'))

        with self.assertRaises(ValueError):
            locked_je.post(self.owner)

    def test_financial_statements_reconciliation_and_tax_views(self):
        self.assertEqual(self.client.get(reverse('finance:journals')).status_code, 200)
        self.assertEqual(self.client.get(reverse('finance:ledger')).status_code, 200)
        tb_resp = self.client.get(reverse('finance:trial_balance'))
        self.assertEqual(tb_resp.status_code, 200)
        self.assertTrue(tb_resp.context['is_balanced'])
        self.assertEqual(self.client.get(reverse('finance:balance_sheet')).status_code, 200)
        self.assertEqual(self.client.get(reverse('finance:cash_flow')).status_code, 200)
        self.assertEqual(self.client.get(reverse('finance:payable_aging')).status_code, 200)

        self.client.post(reverse('finance:reconciliation'), {
            'account': self.cash.id, 'statement_date': date.today().isoformat(), 'statement_balance': '1000.00'
        })
        self.assertTrue(BankReconciliation.objects.filter(account=self.cash, difference=Decimal('0.00')).exists())

        self.client.post(reverse('finance:tax_centers'), {'form_type': 'cost_center', 'code': 'CC-1', 'name': 'HQ'})
        self.client.post(reverse('finance:tax_centers'), {'form_type': 'tax_rate', 'code': 'VAT15', 'name': 'VAT', 'rate': '15.00'})
        self.assertTrue(CostCenter.objects.filter(code='CC-1').exists())
        self.assertTrue(TaxRate.objects.filter(code='VAT15').exists())
