from django.urls import path
from . import views

app_name = 'employees'

urlpatterns = [
    path('', views.employee_list, name='list'),
    path('add/', views.employee_create, name='create'),
    path('departments/', views.department_list, name='departments'),
]
