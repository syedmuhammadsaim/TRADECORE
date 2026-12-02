import secrets
from django.db import models
from apps.common.models import TenantAwareModel


def _default_webhook_secret():
    return f"whsec_{secrets.token_hex(16)}"


class WebhookEndpoint(TenantAwareModel):
    name = models.CharField(max_length=120)
    url = models.URLField()
    secret = models.CharField(max_length=100, default=_default_webhook_secret)
    events = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} ({self.url})"


class WebhookDelivery(TenantAwareModel):
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('delivered', 'Delivered'),
        ('failed', 'Failed'),
    )

    endpoint = models.ForeignKey(WebhookEndpoint, on_delete=models.CASCADE, related_name='deliveries')
    event_type = models.CharField(max_length=80, db_index=True)
    payload = models.JSONField(default=dict)
    response_status = models.IntegerField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class IdempotencyRecord(TenantAwareModel):
    key = models.CharField(max_length=120, db_index=True)
    endpoint = models.CharField(max_length=120)
    response_status = models.IntegerField(default=200)
    response_body = models.JSONField(default=dict)

    class Meta:
        unique_together = ('business', 'key', 'endpoint')
