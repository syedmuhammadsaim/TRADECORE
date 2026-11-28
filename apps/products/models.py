from django.db import models
from django.utils.text import slugify
from apps.common.models import TenantAwareModel

class Category(TenantAwareModel):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='subcategories')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = 'Categories'
        unique_together = ('business', 'slug')
        ordering = ['name']

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} -> {self.name}"
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class Unit(TenantAwareModel):
    name = models.CharField(max_length=50) # e.g. Piece, Kilogram, Box
    short_name = models.CharField(max_length=20) # e.g. pc, kg, bx

    class Meta:
        unique_together = ('business', 'short_name')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.short_name})"

class Product(TenantAwareModel):
    name = models.CharField(max_length=255, db_index=True)
    sku = models.CharField(max_length=100, db_index=True)
    barcode = models.CharField(max_length=100, blank=True, db_index=True)
    
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    unit = models.ForeignKey(Unit, on_delete=models.SET_NULL, null=True, blank=True, related_name='products')
    
    purchase_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, blank=True)
    selling_price = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, blank=True)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, blank=True) # Percentage
    discount_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, blank=True) # Percentage
    
    alert_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=5.00, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='products/', null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    has_variants = models.BooleanField(default=False)

    class Meta:
        unique_together = ('business', 'sku')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.name} [{self.sku}]"

    @property
    def total_stock(self):
        from apps.inventory.models import Stock
        agg = Stock.objects.filter(product=self).aggregate(total=models.Sum('quantity'))
        return agg['total'] or 0

class ProductVariant(TenantAwareModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    name = models.CharField(max_length=100) # e.g., "Size: XL, Color: Blue"
    sku = models.CharField(max_length=100)
    barcode = models.CharField(max_length=100, blank=True)
    additional_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('business', 'sku')

    def __str__(self):
        return f"{self.product.name} ({self.name})"
