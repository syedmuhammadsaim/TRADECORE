from django.db import models
from apps.common.models import TenantAwareModel

class Department(TenantAwareModel):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ['name']
        unique_together = ('business', 'name')

    def __str__(self):
        return self.name

class EmployeeProfile(TenantAwareModel):
    STATUS_CHOICES = (
        ('active', 'Active Full-Time'),
        ('on_leave', 'On Leave'),
        ('terminated', 'Terminated / Resigned'),
    )

    user = models.OneToOneField('accounts.User', on_delete=models.CASCADE, related_name='employee_profile')
    employee_id = models.CharField(max_length=50) # e.g. EMP-001
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='employees')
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
