from django.urls import path
from . import views

app_name = 'branches'

urlpatterns = [
    path('', views.branch_list, name='list'),
    path('add/', views.branch_create, name='create'),
    path('<uuid:branch_id>/edit/', views.branch_edit, name='edit'),
]
