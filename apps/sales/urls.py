from django.urls import path
from . import views

app_name = 'sales'

urlpatterns = [
    path('', views.sale_list, name='list'),
    path('pos/', views.pos_terminal, name='pos'),
    path('pos/search/', views.pos_product_search, name='pos_search'),
    path('pos/checkout/', views.pos_checkout, name='pos_checkout'),
    path('<uuid:sale_id>/', views.sale_detail, name='detail'),
    path('<uuid:sale_id>/return/', views.sale_return_view, name='return'),
]
