from datetime import datetime, date, timedelta
from decimal import Decimal
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Avg, F

from apps.accounts.permissions import business_required
from apps.sales.models import Sale
from apps.purchases.models import Purchase
from apps.inventory.models import Stock, Warehouse
from apps.customers.models import Customer
from apps.suppliers.models import Supplier
from .services import get_sales_report_queryset, export_sales_csv, export_sales_excel, export_sales_pdf

@login_required
@business_required
def reports_dashboard(request):
    business = request.business

    # High level KPIs
    total_revenue = Sale.objects.for_business(business).filter(status='completed').aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')
    total_sales_count = Sale.objects.for_business(business).count()
    total_purchases_spend = Purchase.objects.for_business(business).aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')
    total_receivables = Customer.objects.for_business(business).filter(current_balance__gt=0).aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')
    total_payables = Supplier.objects.for_business(business).filter(current_balance__gt=0).aggregate(tot=Sum('current_balance'))['tot'] or Decimal('0.00')

    # Total inventory capital valuation
    stocks = Stock.objects.for_business(business).select_related('product')
    inventory_val = Decimal('0.00')
    for s in stocks:
        inventory_val += s.quantity * s.product.purchase_price

    return render(request, 'reports/index.html', {
        'total_revenue': total_revenue,
        'total_sales_count': total_sales_count,
        'total_purchases_spend': total_purchases_spend,
        'total_receivables': total_receivables,
        'total_payables': total_payables,
        'inventory_val': inventory_val,
        'page_title': 'Business Intelligence & Reports — TRADECORE'
    })

@login_required
@business_required
def sales_report(request):
    business = request.business
    range_filter = request.GET.get('range', 'this_month')
    start_str = request.GET.get('start_date')
    end_str = request.GET.get('end_date')
    export_format = request.GET.get('export')

    today = date.today()
    start_date = None
    end_date = None

    if range_filter == 'today':
        start_date = today
        end_date = today
    elif range_filter == 'yesterday':
        start_date = today - timedelta(days=1)
        end_date = today - timedelta(days=1)
    elif range_filter == 'last_7_days':
        start_date = today - timedelta(days=7)
        end_date = today
    elif range_filter == 'last_30_days':
        start_date = today - timedelta(days=30)
        end_date = today
    elif range_filter == 'this_month':
        start_date = today.replace(day=1)
        end_date = today
    elif range_filter == 'custom' and start_str and end_str:
        try:
            start_date = datetime.strptime(start_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_str, '%Y-%m-%d').date()
        except ValueError:
            pass

    sales = get_sales_report_queryset(business, start_date, end_date)

    if export_format == 'csv':
        return export_sales_csv(sales, business)
    elif export_format == 'excel':
        return export_sales_excel(sales, business)
    elif export_format == 'pdf':
        return export_sales_pdf(sales, business)

    # Aggregations
    summary = sales.aggregate(
        total_revenue=Sum('total_amount'),
        total_paid=Sum('paid_amount'),
        order_count=Count('id'),
        avg_order=Avg('total_amount')
    )

    return render(request, 'reports/sales.html', {
        'sales': sales[:100],
        'summary': summary,
        'range_filter': range_filter,
        'start_date': start_date,
        'end_date': end_date,
        'page_title': 'Sales Performance Report — TRADECORE'
    })

@login_required
@business_required
def inventory_valuation_report(request):
    business = request.business
    stocks = Stock.objects.for_business(business).select_related('product', 'warehouse')

    total_units = Decimal('0.00')
    total_cost_valuation = Decimal('0.00')
    total_retail_valuation = Decimal('0.00')

    for s in stocks:
        total_units += s.quantity
        total_cost_valuation += s.quantity * s.product.purchase_price
        total_retail_valuation += s.quantity * s.product.selling_price

    potential_margin = total_retail_valuation - total_cost_valuation

    return render(request, 'reports/inventory.html', {
        'stocks': stocks,
        'total_units': total_units,
        'total_cost_valuation': total_cost_valuation,
        'total_retail_valuation': total_retail_valuation,
        'potential_margin': potential_margin,
        'page_title': 'Inventory Asset Valuation Report — TRADECORE'
    })
