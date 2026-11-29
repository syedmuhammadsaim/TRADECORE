import uuid
from django.db import models
from django.utils.text import slugify
from apps.common.models import TimeStampedModel

class Business(TimeStampedModel):
    BUSINESS_TYPES = (
        ('retail', 'Retail Store'),
        ('wholesale', 'Wholesale Distribution'),
        ('supermarket', 'Supermarket / Grocery'),
        ('ecommerce', 'E-Commerce'),
        ('distribution', 'Distribution & Logistics'),
        ('manufacturing', 'Manufacturing'),
        ('restaurant', 'Restaurant / Food Service'),
        ('services', 'Services & Consulting'),
        ('agency', 'Agency'),
        ('electronics', 'Consumer Electronics'),
        ('clothing', 'Apparel & Fashion'),
        ('pharmacy', 'Pharmacy & Health'),
        ('general_trading', 'General Trading'),
        ('other', 'Other Business'),
    )

    name = models.CharField(max_length=255, db_index=True)
    slug = models.SlugField(max_length=255, unique=True)
    business_type = models.CharField(max_length=50, choices=BUSINESS_TYPES, default='general_trading')
    
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    website = models.URLField(blank=True)
    
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, default='United States', blank=True)
    currency = models.CharField(max_length=10, default='USD', blank=True)
    currency_symbol = models.CharField(max_length=10, default='$', blank=True)
    tax_number = models.CharField(max_length=100, blank=True)
    timezone = models.CharField(max_length=50, default='UTC', blank=True)
    
    logo = models.ImageField(upload_to='business_logos/', null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Financial & operational preferences
    fiscal_year_start_month = models.PositiveSmallIntegerField(default=1)
    allow_negative_stock = models.BooleanField(default=False)
    default_tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, blank=True)
    invoice_prefix = models.CharField(max_length=10, default='INV-', blank=True)
    next_invoice_number = models.PositiveIntegerField(default=1001)

    class Meta:
        verbose_name_plural = 'Businesses'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or 'business'
            candidate = base_slug
            counter = 1
            while Business.objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug}-{counter}"
                counter += 1
            self.slug = candidate
        super().save(*args, **kwargs)

class BusinessMembership(TimeStampedModel):
    ROLES = (
        ('platform_admin', 'Platform Super Admin'),
        ('owner', 'Business Owner'),
        ('admin', 'Business Admin'),
        ('manager', 'Manager'),
        ('accountant', 'Accountant'),
        ('sales_staff', 'Sales Staff'),
        ('inventory_manager', 'Inventory Manager'),
        ('employee', 'Employee'),
    )

    user = models.ForeignKey('accounts.User', on_delete=models.CASCADE, related_name='memberships')
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name='memberships')
    role = models.CharField(max_length=30, choices=ROLES, default='employee')
    is_owner = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('user', 'business')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} - {self.business.name} ({self.get_role_display()})"
