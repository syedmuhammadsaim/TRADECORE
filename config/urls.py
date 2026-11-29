from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.public.urls', namespace='public')),
    path('accounts/', include('apps.accounts.urls', namespace='accounts')),
    path('app/', include('apps.businesses.urls', namespace='businesses')),
    path('app/products/', include('apps.products.urls', namespace='products')),
    path('app/inventory/', include('apps.inventory.urls', namespace='inventory')),
    path('app/sales/', include('apps.sales.urls', namespace='sales')),
    path('app/purchases/', include('apps.purchases.urls', namespace='purchases')),
    path('app/customers/', include('apps.customers.urls', namespace='customers')),
    path('app/suppliers/', include('apps.suppliers.urls', namespace='suppliers')),
    path('app/finance/', include('apps.finance.urls', namespace='finance')),
    path('app/branches/', include('apps.branches.urls', namespace='branches')),
    path('app/employees/', include('apps.employees.urls', namespace='employees')),
    path('app/reports/', include('apps.reports.urls', namespace='reports')),
    path('app/notifications/', include('apps.notifications.urls', namespace='notifications')),
    path('app/subscriptions/', include('apps.subscriptions.urls', namespace='subscriptions')),
    path('app/platform/', include('apps.subscriptions.urls')),
    path('app/support/', include('apps.support.urls', namespace='support')),
    path('app/audit/', include('apps.audit.urls', namespace='audit')),
    path('api/v1/', include('apps.api.urls', namespace='api')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
