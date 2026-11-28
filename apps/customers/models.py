from django.db import models
from apps.common.models import TenantAwareModel

class Customer(TenantAwareModel):
    name = models.CharField(max_length=200, db_index=True)
    customer_code = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    company_name = models.CharField(max_length=200, blank=True)
    
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    tax_number = models.CharField(max_length=100, blank=True)
    
    credit_limit = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    opening_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    current_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.00) # Positive means customer owes business (Receivable)
    
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.phone or self.email or 'Walk-in'})"
