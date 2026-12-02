import uuid
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel

class Plan(TimeStampedModel):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    
    price_monthly = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    price_yearly = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    
    # Limits (-1 indicates unlimited)
    max_users = models.IntegerField(default=3, help_text="-1 for unlimited")
    max_branches = models.IntegerField(default=1, help_text="-1 for unlimited")
    max_warehouses = models.IntegerField(default=1, help_text="-1 for unlimited")
    max_products = models.IntegerField(default=100, help_text="-1 for unlimited")
    
    features = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    is_popular = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['sort_order', 'price_monthly']

    def __str__(self):
        return f"{self.name} (${self.price_monthly}/mo)"

    @property
    def is_free(self):
        return self.price_monthly == 0 and self.price_yearly == 0


class Subscription(TimeStampedModel):
    STATUS_CHOICES = (
        ('trialing', 'Trialing'),
        ('active', 'Active'),
        ('past_due', 'Past Due'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    )
    
    BILLING_CYCLE_CHOICES = (
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
    )

    business = models.OneToOneField(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='subscription'
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name='subscriptions'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='trialing')
    billing_cycle = models.CharField(max_length=20, choices=BILLING_CYCLE_CHOICES, default='monthly')
    
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField(null=True, blank=True)
    trial_ends_at = models.DateTimeField(null=True, blank=True)
    grace_period_ends_at = models.DateTimeField(null=True, blank=True)
    auto_renew = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.business.name} - {self.plan.name} ({self.get_status_display()})"

    @property
    def is_valid(self):
        if self.status in ['active', 'trialing']:
            if self.end_date and self.end_date < timezone.now():
                return False
            return True
        return False

    @property
    def days_remaining(self):
        if self.end_date:
            delta = self.end_date - timezone.now()
            return max(0, delta.days)
        if self.trial_ends_at:
            delta = self.trial_ends_at - timezone.now()
            return max(0, delta.days)
        return 0


class SubscriptionInvoice(TimeStampedModel):
    STATUS_CHOICES = (
        ('paid', 'Paid'),
        ('pending', 'Pending'),
        ('failed', 'Failed'),
    )

    business = models.ForeignKey(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='subscription_invoices'
    )
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name='invoices'
    )
    plan_name = models.CharField(max_length=100)
    invoice_number = models.CharField(max_length=50, unique=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    billing_cycle = models.CharField(max_length=20, default='monthly')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='paid')
    payment_method = models.CharField(max_length=50, default='Credit Card')
    paid_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.invoice_number} - {self.business.name} (${self.amount})"


class PaymentGatewayConfig(TimeStampedModel):
    PROVIDERS = (
        ('stripe', 'Stripe'),
        ('paypal', 'PayPal'),
        ('manual_bank', 'Manual Bank / Wire'),
    )
    provider = models.CharField(max_length=30, choices=PROVIDERS, unique=True)
    is_enabled = models.BooleanField(default=False)
    is_live_mode = models.BooleanField(default=False)
    credentials_verified = models.BooleanField(default=False)
    public_key_hint = models.CharField(max_length=40, blank=True)

    def __str__(self):
        return f"{self.get_provider_display()} ({'Enabled' if self.is_enabled else 'Disabled'})"


class SystemBackupLog(TimeStampedModel):
    STATUS_CHOICES = (
        ('completed', 'Completed & Verified'),
        ('failed', 'Failed'),
    )
    backup_file = models.CharField(max_length=255)
    size_bytes = models.BigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    verified = models.BooleanField(default=False)
    retention_days = models.PositiveIntegerField(default=30)
    created_by = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        ordering = ['-created_at']


class BackgroundJobLog(TimeStampedModel):
    STATUS_CHOICES = (
        ('success', 'Success'),
        ('failed', 'Failed'),
    )
    job_name = models.CharField(max_length=120, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success', db_index=True)
    duration_ms = models.PositiveIntegerField(default=0)
    summary = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    class Meta:
        ordering = ['-created_at']
