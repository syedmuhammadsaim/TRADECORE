from django.db import models
from apps.common.models import TenantAwareModel

class Notification(TenantAwareModel):
    TYPE_CHOICES = (
        ('low_stock', 'Low Stock Alert'),
        ('new_sale', 'New Order / Sale'),
        ('payment_due', 'Payment Due / Receivable'),
        ('account', 'Account & Security'),
        ('system', 'System Notice'),
    )

    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='system')
    is_read = models.BooleanField(default=False)
    action_url = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_notification_type_display()}: {self.title}"
