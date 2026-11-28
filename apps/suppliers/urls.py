from django.urls import path
from . import views

app_name = 'suppliers'

urlpatterns = [
    path('', views.supplier_list, name='list'),
    path('add/', views.supplier_create, name='create'),
    path('<uuid:supplier_id>/', views.supplier_detail, name='detail'),
    path('<uuid:supplier_id>/edit/', views.supplier_edit, name='edit'),
]
