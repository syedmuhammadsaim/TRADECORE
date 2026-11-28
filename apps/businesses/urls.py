from django.urls import path
from . import views

app_name = 'businesses'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('onboarding/', views.onboarding, name='onboarding'),
]
