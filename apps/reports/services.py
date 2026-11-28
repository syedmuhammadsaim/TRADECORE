import io
import csv
from decimal import Decimal
from datetime import datetime, timedelta
from django.http import HttpResponse
from django.db.models import Sum, Count, Avg, F

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from apps.sales.models import Sale, SaleItem
from apps.inventory.models import Stock
from apps.products.models import Product

def get_sales_report_queryset(business, start_date=None, end_date=None):
    sales = Sale.objects.for_business(business)
    if start_date:
        sales = sales.filter(sale_date__date__gte=start_date)
    if end_date:
        sales = sales.filter(sale_date__date__lte=end_date)
    return sales.select_related('customer', 'warehouse')

def export_sales_csv(sales, business):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="sales_report_{business.slug}.csv"'

    writer = csv.writer(response)
    writer.writerow(['Invoice #', 'Date', 'Customer', 'Warehouse', 'Status', 'Payment Status', 'Subtotal', 'Tax', 'Discount', 'Total Amount', 'Paid Amount'])

    for s in sales:
        writer.writerow([
            s.invoice_number,
            s.sale_date.strftime('%Y-%m-%d %H:%M'),
            s.customer.name if s.customer else 'Walk-in',
            s.warehouse.name,
            s.get_status_display(),
            s.get_payment_status_display(),
            s.subtotal,
            s.tax_amount,
            s.discount_amount,
            s.total_amount,
            s.paid_amount
        ])

    return response

def export_sales_excel(sales, business):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sales Report"

    # Header styling
    header_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    align_center = Alignment(horizontal="center", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")

    # Title Banner
    ws.merge_cells('A1:K1')
    title_cell = ws['A1']
    title_cell.value = f"{business.name} — Comprehensive Sales Audit Report"
    title_cell.font = Font(name="Calibri", size=14, bold=True, color="0F172A")
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 30

    headers = ['Invoice #', 'Date', 'Customer', 'Warehouse', 'Status', 'Payment', 'Subtotal', 'Tax', 'Discount', 'Total Amount', 'Paid Amount']
    ws.append(headers)
    ws.row_dimensions[2].height = 24

    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=2, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = align_center

    row_idx = 3
    for s in sales:
        ws.append([
            s.invoice_number,
            s.sale_date.strftime('%Y-%m-%d %H:%M'),
            s.customer.name if s.customer else 'Walk-in',
            s.warehouse.name,
            s.get_status_display(),
            s.get_payment_status_display(),
            float(s.subtotal),
            float(s.tax_amount),
            float(s.discount_amount),
            float(s.total_amount),
            float(s.paid_amount)
        ])
        for c in range(7, 12):
            ws.cell(row=row_idx, column=c).alignment = align_right
        row_idx += 1

    # Auto-adjust column width
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="sales_report_{business.slug}.xlsx"'
    return response

def export_sales_pdf(sales, business):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=18,
        textColor=colors.HexColor('#0F172A'),
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#64748B'),
        spaceAfter=15
    )

    story.append(Paragraph(f"<b>{business.name}</b> — Sales Summary Report", title_style))
    story.append(Paragraph(f"Generated from TRADECORE Enterprise Engine &bull; Total records: {sales.count()} &bull; Currency: {business.currency}", subtitle_style))

    # Table data
    data = [['Invoice #', 'Date', 'Customer', 'Status', 'Total', 'Paid']]
    for s in sales[:50]:  # Up to 50 for page fit
        data.append([
            s.invoice_number,
            s.sale_date.strftime('%Y-%m-%d'),
            (s.customer.name[:18] + '..') if s.customer and len(s.customer.name) > 18 else (s.customer.name if s.customer else 'Walk-in'),
            s.get_status_display(),
            f"{business.currency_symbol}{s.total_amount:.2f}",
            f"{business.currency_symbol}{s.paid_amount:.2f}",
        ])

    table = Table(data, colWidths=[100, 75, 140, 75, 80, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E293B')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('ALIGN', (4, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
    ]))

    story.append(table)
    doc.build(story)
    buffer.seek(0)

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="sales_report_{business.slug}.pdf"'
    return response
