from django.urls import path
from . import views

app_name = 'support'

urlpatterns = [
    path('', views.ticket_list, name='list'),
    path('create/', views.create_ticket, name='create'),
    path('<uuid:ticket_id>/', views.ticket_detail, name='detail'),
]
