from django.urls import path
from . import views

app_name = 'inventory'

urlpatterns = [
    path('', views.inventory_overview, name='overview'),
    path('adjust/', views.stock_adjust, name='adjust'),
    path('transfer/', views.stock_transfer, name='transfer'),
    path('warehouses/', views.warehouse_list, name='warehouses'),
    path('movements/', views.movement_history, name='movements'),
]
