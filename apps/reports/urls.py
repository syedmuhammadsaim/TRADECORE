from django.urls import path
from . import views, analytics_views

app_name = 'reports'

urlpatterns = [
    path('', views.reports_dashboard, name='index'),
    path('dashboard/', views.reports_dashboard, name='dashboard'),
    path('sales/', views.sales_report, name='sales'),
    path('inventory-valuation/', views.inventory_valuation_report, name='inventory'),
    path('analytics/', analytics_views.analytics_hub, name='analytics'),
]
