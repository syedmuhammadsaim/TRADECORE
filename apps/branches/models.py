from django.db import models
from apps.common.models import TenantAwareModel

class Branch(TenantAwareModel):
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=50)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    
    manager = models.ForeignKey('accounts.User', on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_branches')
    default_warehouse = models.ForeignKey('inventory.Warehouse', on_delete=models.SET_NULL, null=True, blank=True, related_name='branches')
    
    is_main = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Branches'
        ordering = ['name']
        unique_together = ('business', 'code')

    def __str__(self):
        return f"{self.name} ({self.code})"
