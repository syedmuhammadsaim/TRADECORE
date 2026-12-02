from django.urls import path
from . import views, platform_views, monitoring_views

app_name = 'subscriptions'

urlpatterns = [
    # Tenant subscription self-service
    path('', views.my_subscription, name='my_subscription'),
    path('plans/', views.plans_list, name='plans'),
    path('select/<uuid:plan_id>/', views.select_plan, name='select_plan'),

    # Platform Super Admin
    path('platform/', platform_views.platform_dashboard, name='platform_dashboard'),
    path('platform/businesses/', platform_views.platform_businesses, name='platform_businesses'),
    path('platform/businesses/<uuid:business_id>/toggle-status/', platform_views.platform_toggle_business_status, name='platform_toggle_status'),
    path('platform/subscriptions/', platform_views.platform_subscriptions, name='platform_subscriptions'),
    path('platform/plans/', platform_views.platform_plans, name='platform_plans'),
    path('platform/health/', monitoring_views.system_health_dashboard, name='platform_health'),
]
