from decimal import Decimal
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, Count
from django.utils import timezone

from apps.accounts.permissions import business_required, role_required
from apps.audit.models import AuditLog
from apps.sales.models import Sale
from .models import (
    EmployeeProfile, EmployeeShift, Attendance, LeaveRequest,
    Holiday, SalaryStructure, PayrollRun, Payslip
)


@login_required
@business_required
def attendance_board(request):
    business = request.business
    today = timezone.now().date()
    employees = EmployeeProfile.objects.for_business(business).filter(status='active').select_related('user', 'department')

    if request.method == 'POST':
        action = request.POST.get('action')
        emp_id = request.POST.get('employee_id')
        emp = get_object_or_404(EmployeeProfile.objects.for_business(business), id=emp_id) if emp_id else EmployeeProfile.objects.for_business(business).filter(user=request.user).first()
        if not emp:
            messages.error(request, 'No active employee profile found.')
            return redirect('employees:attendance')

        now_time = timezone.localtime().time()
        att, _ = Attendance.objects.get_or_create(business=business, employee=emp, date=today)
        if action == 'check_in':
            att.check_in = now_time
            att.status = request.POST.get('status', 'present')
            att.save()
            messages.success(request, f'Checked in {emp.user.get_full_name()} at {now_time.strftime("%H:%M")}.')
        elif action == 'check_out':
            att.check_out = now_time
            att.save()
            messages.success(request, f'Checked out {emp.user.get_full_name()} at {now_time.strftime("%H:%M")}.')
        return redirect('employees:attendance')

    records = Attendance.objects.for_business(business).select_related('employee__user', 'employee__department')[:60]
    return render(request, 'employees/attendance.html', {
        'employees': employees,
        'records': records,
        'today': today,
        'page_title': 'Employee Attendance & Check-In — TRADECORE'
    })


@login_required
@business_required
def shifts_and_holidays(request):
    business = request.business
    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'shift':
            EmployeeShift.objects.get_or_create(
                business=business, name=request.POST.get('name', '').strip(),
                defaults={
                    'start_time': request.POST.get('start_time'),
                    'end_time': request.POST.get('end_time'),
                    'grace_minutes': int(request.POST.get('grace_minutes', 15) or 15),
                }
            )
            messages.success(request, 'Work shift schedule saved.')
        elif form_type == 'holiday':
            Holiday.objects.get_or_create(
                business=business, name=request.POST.get('name', '').strip(), date=request.POST.get('date'),
                defaults={'description': request.POST.get('description', '')}
            )
            messages.success(request, 'Holiday added to calendar.')
        return redirect('employees:shifts_holidays')

    return render(request, 'employees/shifts_holidays.html', {
        'shifts': EmployeeShift.objects.for_business(business),
        'holidays': Holiday.objects.for_business(business),
        'page_title': 'Shift Scheduling & Holiday Calendar — TRADECORE'
    })


@login_required
@business_required
def leave_list(request):
    business = request.business
    employees = EmployeeProfile.objects.for_business(business).select_related('user')
    if request.method == 'POST':
        emp = get_object_or_404(EmployeeProfile.objects.for_business(business), id=request.POST.get('employee'))
        LeaveRequest.objects.create(
            business=business,
            employee=emp,
            leave_type=request.POST.get('leave_type', 'annual'),
            start_date=request.POST.get('start_date'),
            end_date=request.POST.get('end_date'),
            reason=request.POST.get('reason', '')
        )
        messages.success(request, 'Leave request submitted.')
        return redirect('employees:leaves')

    leaves = LeaveRequest.objects.for_business(business).select_related('employee__user', 'approved_by')[:50]
    return render(request, 'employees/leaves.html', {
        'leaves': leaves,
        'employees': employees,
        'page_title': 'Leave Management — TRADECORE'
    })


@login_required
@business_required
@role_required('owner', 'admin', 'manager')
def leave_decision(request, leave_id):
    if request.method == 'POST':
        lr = get_object_or_404(LeaveRequest.objects.for_business(request.business), id=leave_id)
        decision = request.POST.get('decision')
        if decision in ('approved', 'rejected'):
            lr.status = decision
            lr.approved_by = request.user
            lr.save(update_fields=['status', 'approved_by'])
            messages.success(request, f'Leave request {decision}.')
    return redirect('employees:leaves')


@login_required
@business_required
@role_required('owner', 'admin', 'accountant', 'manager')
def payroll_list(request):
    business = request.business
    employees = EmployeeProfile.objects.for_business(business).filter(status='active').select_related('user', 'salary_structure')

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'salary_structure':
            emp = get_object_or_404(EmployeeProfile.objects.for_business(business), id=request.POST.get('employee'))
            SalaryStructure.objects.update_or_create(
                business=business, employee=emp,
                defaults={
                    'basic_salary': Decimal(request.POST.get('basic_salary', '0') or '0'),
                    'housing_allowance': Decimal(request.POST.get('housing_allowance', '0') or '0'),
                    'transport_allowance': Decimal(request.POST.get('transport_allowance', '0') or '0'),
                    'tax_deduction': Decimal(request.POST.get('tax_deduction', '0') or '0'),
                }
            )
            messages.success(request, f'Salary structure updated for {emp.user.get_full_name()}.')
            return redirect('employees:payroll')

        elif action == 'run_payroll':
            month = request.POST.get('month', '').strip()
            if not month:
                messages.error(request, 'Please select a payroll month.')
                return redirect('employees:payroll')
            if PayrollRun.objects.for_business(business).filter(month=month).exists():
                messages.warning(request, f'Payroll for {month} has already been processed.')
                return redirect('employees:payroll')

            with transaction.atomic():
                run = PayrollRun.objects.create(business=business, month=month, processed_by=request.user)
                tot_gross = Decimal('0.00')
                tot_net = Decimal('0.00')
                for emp in employees:
                    ss = getattr(emp, 'salary_structure', None)
                    basic = ss.basic_salary if ss else emp.salary
                    allow = (ss.housing_allowance + ss.transport_allowance) if ss else Decimal('0.00')
                    ded = ss.total_deductions if ss else Decimal('0.00')
                    net = max(Decimal('0.00'), basic + allow - ded)
                    Payslip.objects.create(
                        payroll_run=run, employee=emp, basic_salary=basic,
                        allowances=allow, deductions=ded, net_pay=net
                    )
                    tot_gross += (basic + allow)
                    tot_net += net
                run.total_gross = tot_gross
                run.total_net = tot_net
                run.save(update_fields=['total_gross', 'total_net'])
                messages.success(request, f'Payroll for {month} processed ({employees.count()} payslips generated).')
                return redirect('employees:payroll')

    runs = PayrollRun.objects.for_business(business).prefetch_related('payslips__employee__user')[:12]
    return render(request, 'employees/payroll.html', {
        'employees': employees,
        'runs': runs,
        'current_month': timezone.now().strftime('%Y-%m'),
        'page_title': 'Payroll & Salary Structures — TRADECORE'
    })


@login_required
@business_required
def employee_performance(request):
    business = request.business
    sales_by_staff = Sale.objects.for_business(business).filter(
        status='completed', created_by__isnull=False
    ).values('created_by__email', 'created_by__first_name', 'created_by__last_name').annotate(
        total_invoices=Count('id'),
        total_revenue=Sum('total_amount')
    ).order_by('-total_revenue')

    activity_logs = AuditLog.objects.filter(business=business).select_related('user').order_by('-timestamp')[:30]

    return render(request, 'employees/performance.html', {
        'sales_by_staff': sales_by_staff,
        'activity_logs': activity_logs,
        'page_title': 'Employee Performance & Activity — TRADECORE'
    })
