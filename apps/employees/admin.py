from django.contrib import admin
from .models import (
    Department, EmployeeShift, EmployeeProfile, Attendance,
    LeaveRequest, Holiday, SalaryStructure, PayrollRun, Payslip
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'business')
    search_fields = ('name', 'business__name')
    list_filter = ('business',)


@admin.register(EmployeeShift)
class EmployeeShiftAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_time', 'end_time', 'grace_minutes', 'business')


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'business', 'employee_id', 'department', 'shift', 'designation', 'salary', 'status')
    list_filter = ('status', 'business', 'department')
    search_fields = ('user__email', 'employee_id', 'designation')


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ('employee', 'date', 'check_in', 'check_out', 'status', 'business')
    list_filter = ('status', 'date', 'business')


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ('employee', 'leave_type', 'start_date', 'end_date', 'status', 'approved_by')
    list_filter = ('status', 'leave_type', 'business')


@admin.register(Holiday)
class HolidayAdmin(admin.ModelAdmin):
    list_display = ('name', 'date', 'is_recurring', 'business')


@admin.register(SalaryStructure)
class SalaryStructureAdmin(admin.ModelAdmin):
    list_display = ('employee', 'basic_salary', 'housing_allowance', 'transport_allowance', 'tax_deduction')


@admin.register(PayrollRun)
class PayrollRunAdmin(admin.ModelAdmin):
    list_display = ('month', 'business', 'status', 'total_gross', 'total_net', 'processed_at')
    list_filter = ('status', 'business')
