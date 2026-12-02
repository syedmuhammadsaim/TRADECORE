from django.urls import path
from . import views, hr_views

app_name = 'employees'

urlpatterns = [
    path('', views.employee_list, name='list'),
    path('add/', views.employee_create, name='create'),
    path('departments/', views.department_list, name='departments'),
    path('attendance/', hr_views.attendance_board, name='attendance'),
    path('shifts-holidays/', hr_views.shifts_and_holidays, name='shifts_holidays'),
    path('leaves/', hr_views.leave_list, name='leaves'),
    path('leaves/<uuid:leave_id>/decision/', hr_views.leave_decision, name='leave_decision'),
    path('payroll/', hr_views.payroll_list, name='payroll'),
    path('performance/', hr_views.employee_performance, name='performance'),
]
