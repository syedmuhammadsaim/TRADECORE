from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'api'

router = DefaultRouter()
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'products', views.ProductViewSet, basename='product')
router.register(r'customers', views.CustomerViewSet, basename='customer')
router.register(r'suppliers', views.SupplierViewSet, basename='supplier')
router.register(r'warehouses', views.WarehouseViewSet, basename='warehouse')
router.register(r'stock', views.StockViewSet, basename='stock')
router.register(r'sales', views.SaleViewSet, basename='sale')
router.register(r'purchases', views.PurchaseViewSet, basename='purchase')
router.register(r'expenses', views.ExpenseViewSet, basename='expense')
router.register(r'journals', views.JournalEntryViewSet, basename='journal')
router.register(r'branches', views.BranchViewSet, basename='branch')
router.register(r'employees', views.EmployeeViewSet, basename='employee')
router.register(r'webhooks', views.WebhookEndpointViewSet, basename='webhook')

urlpatterns = [
    path('openapi.json', views.openapi_schema_view, name='openapi_schema'),
    path('docs/', views.swagger_ui_view, name='swagger_docs'),
    path('', include(router.urls)),
]
