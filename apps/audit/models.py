import uuid
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel

class AuditLog(TimeStampedModel):
    ACTION_CHOICES = (
        ('create', 'Create Record'),
        ('update', 'Update Record'),
        ('delete', 'Delete Record'),
        ('login', 'User Login'),
        ('logout', 'User Logout'),
        ('export', 'Data Export'),
        ('status_change', 'Status Change'),
        ('checkout', 'POS / Sale Checkout'),
        ('other', 'Other Action'),
    )

    MODULE_CHOICES = (
        ('auth', 'Authentication & Access'),
        ('products', 'Products & Catalog'),
        ('inventory', 'Inventory & Warehouses'),
        ('sales', 'Sales & Point of Sale'),
        ('purchases', 'Purchases & Procurement'),
        ('finance', 'Finance & Accounting'),
        ('customers', 'CRM & Customers'),
        ('suppliers', 'Suppliers'),
        ('subscriptions', 'Subscriptions & Billing'),
        ('branches', 'Branches'),
        ('employees', 'Employees & Roles'),
        ('system', 'System & Configuration'),
    )

    business = models.ForeignKey(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='audit_logs'
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=30, choices=ACTION_CHOICES, default='other')
    module = models.CharField(max_length=30, choices=MODULE_CHOICES, default='system')
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['business', '-timestamp']),
            models.Index(fields=['business', 'module']),
            models.Index(fields=['business', 'action']),
        ]

    def __str__(self):
        user_str = self.user.email if self.user else "System"
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M')}] {self.business.name} | {user_str} - {self.action} on {self.module}"
