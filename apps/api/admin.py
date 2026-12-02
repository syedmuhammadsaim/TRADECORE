from django.contrib import admin
from .models import WebhookEndpoint, WebhookDelivery, IdempotencyRecord


@admin.register(WebhookEndpoint)
class WebhookEndpointAdmin(admin.ModelAdmin):
    list_display = ('name', 'url', 'business', 'is_active', 'created_at')
    list_filter = ('is_active', 'business')


@admin.register(WebhookDelivery)
class WebhookDeliveryAdmin(admin.ModelAdmin):
    list_display = ('endpoint', 'event_type', 'status', 'response_status', 'created_at')
    list_filter = ('status', 'event_type')


@admin.register(IdempotencyRecord)
class IdempotencyRecordAdmin(admin.ModelAdmin):
    list_display = ('key', 'endpoint', 'business', 'response_status', 'created_at')
