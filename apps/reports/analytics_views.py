import csv
import io
from datetime import timedelta
from decimal import Decimal
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, F
from django.http import HttpResponse
from django.utils import timezone

from apps.accounts.permissions import business_required
from apps.sales.models import Sale, SaleItem
from apps.purchases.models import Purchase
from apps.inventory.models import ProductBatch, StockMovement
from apps.finance.models import Expense
from apps.customers.models import Customer
from apps.suppliers.models import Supplier


@login_required
@business_required
def analytics_hub(request):
    business = request.business
    now = timezone.now()
    today = now.date()

    completed_sales = Sale.objects.for_business(business).filter(status='completed')

    # Daily, Weekly, Monthly, Yearly Sales
    daily_sales = completed_sales.filter(sale_date__date=today).aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')
    weekly_sales = completed_sales.filter(sale_date__gte=now - timedelta(days=7)).aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')
    monthly_sales = completed_sales.filter(sale_date__year=today.year, sale_date__month=today.month).aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')
    yearly_sales = completed_sales.filter(sale_date__year=today.year).aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')

    # Product-wise Profit
    sale_items = SaleItem.objects.filter(sale__business=business, sale__status='completed').select_related('product', 'product__category')
    product_profit_map = {}
    category_sales_map = {}
    for si in sale_items:
        pid = str(si.product_id)
        cost = si.quantity * si.product.purchase_price
        rev = si.total_amount
        if pid not in product_profit_map:
            product_profit_map[pid] = {
                'name': si.product.name, 'sku': si.product.sku,
                'qty': Decimal('0.00'), 'revenue': Decimal('0.00'),
                'cost': Decimal('0.00'), 'profit': Decimal('0.00')
            }
        product_profit_map[pid]['qty'] += si.quantity
        product_profit_map[pid]['revenue'] += rev
        product_profit_map[pid]['cost'] += cost
        product_profit_map[pid]['profit'] += (rev - cost)

        cat_name = si.product.category.name if si.product.category else 'Uncategorized'
        category_sales_map[cat_name] = category_sales_map.get(cat_name, Decimal('0.00')) + rev

    product_profits = sorted(product_profit_map.values(), key=lambda x: x['profit'], reverse=True)[:15]
    category_sales = sorted(category_sales_map.items(), key=lambda x: x[1], reverse=True)

    # Branch / Warehouse & Cashier Performance
    warehouse_perf = completed_sales.values('warehouse__name').annotate(
        count=Count('id'), revenue=Sum('total_amount')
    ).order_by('-revenue')
    cashier_perf = completed_sales.filter(created_by__isnull=False).values(
        'created_by__email', 'created_by__first_name', 'created_by__last_name'
    ).annotate(count=Count('id'), revenue=Sum('total_amount')).order_by('-revenue')

    # Expiry & Movement & Expense & Purchase & Customer/Supplier Analytics
    expiring_batches = ProductBatch.objects.for_business(business).filter(
        expiry_date__lte=today + timedelta(days=30), quantity__gt=0
    ).select_related('product', 'warehouse')[:10]
    expense_by_cat = Expense.objects.for_business(business).values('category__name').annotate(
        total=Sum('amount')
    ).order_by('-total')
    top_customers = Customer.objects.for_business(business).order_by('-current_balance')[:5]
    top_suppliers = Supplier.objects.for_business(business).order_by('-current_balance')[:5]
    total_purchase_spend = Purchase.objects.for_business(business).aggregate(tot=Sum('total_amount'))['tot'] or Decimal('0.00')

    # Export Handling (CSV, Excel, PDF)
    export_fmt = request.GET.get('export')
    if export_fmt == 'csv':
        resp = HttpResponse(content_type='text/csv')
        resp['Content-Disposition'] = f'attachment; filename="tradecore_profit_analytics_{today}.csv"'
        writer = csv.writer(resp)
        writer.writerow(['Product', 'SKU', 'Qty Sold', 'Revenue', 'Cost', 'Net Profit'])
        for row in product_profits:
            writer.writerow([row['name'], row['sku'], row['qty'], row['revenue'], row['cost'], row['profit']])
        return resp

    if export_fmt == 'xlsx':
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = 'Product Profit Analytics'
        ws.append(['Product', 'SKU', 'Qty Sold', 'Revenue', 'Cost', 'Net Profit'])
        for row in product_profits:
            ws.append([row['name'], row['sku'], float(row['qty']), float(row['revenue']), float(row['cost']), float(row['profit'])])
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        resp = HttpResponse(buf.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        resp['Content-Disposition'] = f'attachment; filename="tradecore_profit_analytics_{today}.xlsx"'
        return resp

    if export_fmt == 'pdf':
        from reportlab.pdfgen import canvas
        buf = io.BytesIO()
        p = canvas.Canvas(buf)
        p.setFont('Helvetica-Bold', 14)
        p.drawString(50, 800, f"{business.name} — Enterprise Profit & Sales Analytics")
        p.setFont('Helvetica', 10)
        p.drawString(50, 780, f"Daily: {daily_sales} | Weekly: {weekly_sales} | Monthly: {monthly_sales} | Yearly: {yearly_sales}")
        y = 750
        for row in product_profits[:20]:
            p.drawString(50, y, f"{row['name']} ({row['sku']}) - Qty: {row['qty']} | Rev: {row['revenue']} | Profit: {row['profit']}")
            y -= 18
        p.showPage()
        p.save()
        buf.seek(0)
        resp = HttpResponse(buf.getvalue(), content_type='application/pdf')
        resp['Content-Disposition'] = f'attachment; filename="tradecore_profit_analytics_{today}.pdf"'
        return resp

    return render(request, 'reports/analytics.html', {
        'daily_sales': daily_sales,
        'weekly_sales': weekly_sales,
        'monthly_sales': monthly_sales,
        'yearly_sales': yearly_sales,
        'product_profits': product_profits,
        'category_sales': category_sales,
        'warehouse_perf': warehouse_perf,
        'cashier_perf': cashier_perf,
        'expiring_batches': expiring_batches,
        'expense_by_cat': expense_by_cat,
        'top_customers': top_customers,
        'top_suppliers': top_suppliers,
        'total_purchase_spend': total_purchase_spend,
        'page_title': 'Enterprise Analytics Hub — TRADECORE'
    })
