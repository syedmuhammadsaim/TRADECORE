import uuid
from django.db import models

class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class TenantAwareQuerySet(models.QuerySet):
    def for_business(self, business):
        if not business:
            return self.none()
        return self.filter(business=business)

class TenantAwareManager(models.Manager.from_queryset(TenantAwareQuerySet)):
    pass

class TenantAwareModel(TimeStampedModel):
    business = models.ForeignKey(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='%(class)s_records',
        db_index=True
    )

    objects = TenantAwareManager()

    class Meta:
        abstract = True
