from django.urls import path
from . import views, accounting_views

app_name = 'finance'

urlpatterns = [
    path('', views.accounts_overview, name='index'),
    path('accounts/', views.accounts_overview, name='accounts'),
    path('accounts/add/', views.account_create, name='account_create'),
    path('expenses/', views.expense_list, name='expenses'),
    path('expenses/add/', views.expense_create, name='expense_create'),
    path('profit-loss/', views.profit_and_loss, name='pnl'),
    path('journals/', accounting_views.journal_entries, name='journals'),
    path('journals/<uuid:entry_id>/post/', accounting_views.journal_post, name='journal_post'),
    path('ledger/', accounting_views.general_ledger, name='ledger'),
    path('trial-balance/', accounting_views.trial_balance, name='trial_balance'),
    path('balance-sheet/', accounting_views.balance_sheet, name='balance_sheet'),
    path('cash-flow/', accounting_views.cash_flow_statement, name='cash_flow'),
    path('reconciliation/', accounting_views.bank_reconciliation, name='reconciliation'),
    path('fiscal-years/', accounting_views.fiscal_years_view, name='fiscal_years'),
    path('fiscal-years/<uuid:fy_id>/close/', accounting_views.close_fiscal_year, name='close_fiscal_year'),
    path('tax-centers/', accounting_views.tax_and_cost_centers, name='tax_centers'),
    path('payable-aging/', accounting_views.payable_aging, name='payable_aging'),
]
