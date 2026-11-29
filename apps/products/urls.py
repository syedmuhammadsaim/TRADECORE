from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.product_list, name='list'),
    path('add/', views.product_create, name='create'),
    path('create/', views.product_create, name='create_alias'),
    path('<uuid:product_id>/edit/', views.product_edit, name='edit'),
    path('<uuid:product_id>/delete/', views.product_delete, name='delete'),
    path('categories/', views.category_list, name='category_list'),
    path('units/', views.unit_list, name='unit_list'),
]
