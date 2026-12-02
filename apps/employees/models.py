from decimal import Decimal
from django.db import models
from django.utils import timezone
from apps.common.models import TenantAwareModel


class Department(TenantAwareModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        unique_together = ('business', 'name')

    def __str__(self):
        return self.name


class EmployeeShift(TenantAwareModel):
    name = models.CharField(max_length=100)
    start_time = models.TimeField()
    end_time = models.TimeField()
    grace_minutes = models.PositiveSmallIntegerField(default=15)

    class Meta:
        ordering = ['start_time']
        unique_together = ('business', 'name')

    def __str__(self):
        return f"{self.name} ({self.start_time} - {self.end_time})"


class EmployeeProfile(TenantAwareModel):
    STATUS_CHOICES = (
        ('active', 'Active Full-Time'),
        ('on_leave', 'On Leave'),
        ('terminated', 'Terminated / Resigned'),
    )

    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='employee_profile')
    employee_id = models.CharField(max_length=50)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    shift = models.ForeignKey(EmployeeShift, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
    designation = models.CharField(max_length=100)
    salary = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    date_of_joining = models.DateField(null=True, blank=True)
    emergency_contact = models.CharField(max_length=100, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    class Meta:
        ordering = ['employee_id']
        unique_together = ('business', 'employee_id')

    def __str__(self):
        return f"{self.user.get_full_name()} [{self.employee_id}] - {self.designation}"


class Attendance(TenantAwareModel):
    STATUS_CHOICES = (
        ('present', 'Present'),
        ('late', 'Late'),
        ('half_day', 'Half Day'),
        ('absent', 'Absent'),
    )

    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField(default=timezone.now, db_index=True)
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='present')
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-date']
        unique_together = ('employee', 'date')


class LeaveRequest(TenantAwareModel):
    LEAVE_TYPES = (
        ('annual', 'Annual Leave'),
        ('sick', 'Sick Leave'),
        ('casual', 'Casual Leave'),
        ('unpaid', 'Unpaid Leave'),
    )
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    employee = models.ForeignKey(EmployeeProfile, on_delete=models.CASCADE, related_name='leave_requests')
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPES, default='annual')
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    approved_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class Holiday(TenantAwareModel):
    name = models.CharField(max_length=120)
    date = models.DateField(db_index=True)
    is_recurring = models.BooleanField(default=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['date']
        unique_together = ('business', 'date', 'name')


class SalaryStructure(TenantAwareModel):
    employee = models.OneToOneField(EmployeeProfile, on_delete=models.CASCADE, related_name='salary_structure')
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    housing_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    tax_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    other_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))

    @property
    def gross_salary(self):
        return self.basic_salary + self.housing_allowance + self.transport_allowance

    @property
    def total_deductions(self):
        return self.tax_deduction + self.other_deduction

    @property
    def net_salary(self):
        return max(Decimal('0.00'), self.gross_salary - self.total_deductions)


class PayrollRun(TenantAwareModel):
    STATUS_CHOICES = (
        ('draft', 'Draft'),
        ('processed', 'Processed & Disbursed'),
    )

    month = models.CharField(max_length=20, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='processed')
    total_gross = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    total_net = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'))
    processed_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)
    processed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-processed_at']
        unique_together = ('business', 'month')


class Payslip(models.Model):
    payroll_run = models.ForeignKey(PayrollRun, on_delete=models.CASCADE, related_name='payslips')
    employee = models.ForeignKey(EmployeeProfile, on_delete=models.PROTECT, related_name='payslips')
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    net_pay = models.DecimalField(max_digits=12, decimal_places=2)
    is_paid = models.BooleanField(default=True)
