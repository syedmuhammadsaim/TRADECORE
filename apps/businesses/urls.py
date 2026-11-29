from django.urls import path
from . import views

app_name = 'businesses'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('dashboard/', views.dashboard, name='dashboard_alias'),
    path('onboarding/', views.onboarding, name='onboarding'),
    path('settings/', views.business_settings, name='settings'),
    path('workspaces/', views.business_list, name='list'),
    path('switch/<uuid:business_id>/', views.switch_business, name='switch'),
]
