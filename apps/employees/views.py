import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction

from apps.accounts.permissions import business_required, role_required
from apps.accounts.models import User
from apps.businesses.models import BusinessMembership
from .models import EmployeeProfile, Department
from .forms import EmployeeCreateForm, DepartmentForm

@login_required
@business_required
def employee_list(request):
    business = request.business
    memberships = BusinessMembership.objects.filter(business=business, is_active=True).select_related('user', 'user__employee_profile')

    return render(request, 'employees/list.html', {
        'memberships': memberships,
        'page_title': 'Team & Staff Accounts — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin')
def employee_create(request):
    business = request.business
    if request.method == 'POST':
        form = EmployeeCreateForm(request.POST, business=business)
        if form.is_valid():
            email = form.cleaned_data['email']
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            phone = form.cleaned_data['phone']
            role = form.cleaned_data['role']
            dept = form.cleaned_data['department']
            designation = form.cleaned_data['designation']
            salary = form.cleaned_data['salary'] or 0

            with transaction.atomic():
                user = User.objects.filter(email=email).first()
                if not user:
                    temp_password = secrets.token_urlsafe(10)
                    user = User.objects.create_user(
                        email=email,
                        password=temp_password,
                        first_name=first_name,
                        last_name=last_name,
                        phone=phone
                    )

                membership, created = BusinessMembership.objects.get_or_create(
                    user=user,
                    business=business,
                    defaults={'role': role, 'is_active': True}
                )
                if not created:
                    membership.role = role
                    membership.is_active = True
                    membership.save()

                emp_count = EmployeeProfile.objects.for_business(business).count() + 1
                emp_id = f"EMP-{emp_count:04d}"

                EmployeeProfile.objects.create(
                    business=business,
                    user=user,
                    employee_id=emp_id,
                    department=dept,
                    designation=designation,
                    salary=salary
                )

                messages.success(request, f'Employee account created for {user.email} with role "{membership.get_role_display()}".')
                return redirect('employees:list')
    else:
        form = EmployeeCreateForm(business=business)

    return render(request, 'employees/form.html', {
        'form': form,
        'page_title': 'Invite / Add Staff Member — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin')
def department_list(request):
    business = request.business
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            dept = form.save(commit=False)
            dept.business = business
            dept.save()
            messages.success(request, f'Department "{dept.name}" added.')
            return redirect('employees:departments')
    else:
        form = DepartmentForm()

    departments = Department.objects.for_business(business)
    return render(request, 'employees/departments.html', {
        'departments': departments,
        'form': form,
        'page_title': 'Departments — TRADECORE'
    })
