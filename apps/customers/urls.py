from django.urls import path
from . import views

app_name = 'customers'

urlpatterns = [
    path('', views.customer_list, name='list'),
    path('add/', views.customer_create, name='create'),
    path('groups/', views.customer_groups, name='groups'),
    path('aging/', views.receivable_aging, name='aging'),
    path('<uuid:customer_id>/', views.customer_detail, name='detail'),
    path('<uuid:customer_id>/edit/', views.customer_edit, name='edit'),
]
