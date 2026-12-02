from django.urls import path
from . import views, advanced_views

app_name = 'purchases'

urlpatterns = [
    path('', views.purchase_list, name='list'),
    path('add/', views.purchase_create, name='create'),
    path('requisitions/', advanced_views.requisition_list, name='requisitions'),
    path('requisitions/<uuid:req_id>/approve/', advanced_views.requisition_approve, name='requisition_approve'),
    path('grns/', advanced_views.grn_list, name='grns'),
    path('debit-notes/', advanced_views.debit_note_list, name='debit_notes'),
    path('<uuid:purchase_id>/', views.purchase_detail, name='detail'),
]
