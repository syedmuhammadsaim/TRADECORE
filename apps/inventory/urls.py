from django.urls import path
from . import views, advanced_views

app_name = 'inventory'

urlpatterns = [
    path('', views.inventory_overview, name='overview'),
    path('adjust/', views.stock_adjust, name='adjust'),
    path('transfer/', views.stock_transfer, name='transfer'),
    path('warehouses/', views.warehouse_list, name='warehouses'),
    path('movements/', views.movement_history, name='movements'),
    path('batches/', advanced_views.batch_list, name='batches'),
    path('batches/<uuid:batch_id>/writeoff/', advanced_views.batch_writeoff, name='batch_writeoff'),
    path('serials/', advanced_views.serial_list, name='serials'),
    path('counts/', advanced_views.stock_count_list, name='counts'),
    path('reorders/', advanced_views.reorder_suggestions, name='reorders'),
    path('transfer-approvals/', advanced_views.transfer_approval_list, name='transfer_approvals'),
    path('transfer-approvals/<uuid:transfer_id>/approve/', advanced_views.transfer_approve, name='transfer_approve'),
]
