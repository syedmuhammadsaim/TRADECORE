from django.contrib import admin
from .models import Department, EmployeeProfile

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'business')
    search_fields = ('name', 'business__name')
    list_filter = ('business',)

@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'business', 'employee_id', 'department', 'designation', 'salary', 'status')
    list_filter = ('status', 'business', 'department')
    search_fields = ('user__email', 'employee_id', 'designation')
