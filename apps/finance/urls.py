from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    path('', views.accounts_overview, name='index'),
    path('accounts/', views.accounts_overview, name='accounts'),
    path('accounts/add/', views.account_create, name='account_create'),
    path('expenses/', views.expense_list, name='expenses'),
    path('expenses/add/', views.expense_create, name='expense_create'),
    path('profit-loss/', views.profit_and_loss, name='pnl'),
]
