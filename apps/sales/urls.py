from django.urls import path
from . import views, register_views

app_name = 'sales'

urlpatterns = [
    path('', views.sale_list, name='list'),
    path('pos/', views.pos_terminal, name='pos'),
    path('pos/search/', views.pos_product_search, name='pos_search'),
    path('pos/checkout/', views.pos_checkout, name='pos_checkout'),
    path('pos/park/', views.pos_park_order, name='pos_park'),
    path('pos/parked/', views.pos_parked_list, name='pos_parked'),
    path('pos/parked/<uuid:parked_id>/delete/', views.pos_delete_parked, name='pos_delete_parked'),
    path('pos/sync-offline/', views.pos_sync_offline, name='pos_sync_offline'),
    path('registers/', register_views.register_list, name='registers'),
    path('registers/<uuid:register_id>/open/', register_views.shift_open, name='shift_open'),
    path('shifts/<uuid:shift_id>/', register_views.shift_detail, name='shift_detail'),
    path('shifts/<uuid:shift_id>/drawer/', register_views.drawer_movement_create, name='drawer_movement'),
    path('shifts/<uuid:shift_id>/close/', register_views.shift_close, name='shift_close'),
    path('<uuid:sale_id>/', views.sale_detail, name='detail'),
    path('<uuid:sale_id>/receipt/', views.sale_thermal_receipt, name='receipt'),
    path('<uuid:sale_id>/return/', views.sale_return_view, name='return'),
    path('returns/<uuid:return_id>/approve/', views.sale_return_approve, name='return_approve'),
    path('returns/<uuid:return_id>/reject/', views.sale_return_reject, name='return_reject'),
]
