from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from apps.accounts.permissions import business_required, role_required
from .models import Branch
from .forms import BranchForm

@login_required
@business_required
def branch_list(request):
    business = request.business
    branches = Branch.objects.for_business(business).select_related('manager', 'default_warehouse')

    return render(request, 'branches/list.html', {
        'branches': branches,
        'page_title': 'Branches & Stores — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin')
def branch_create(request):
    business = request.business
    if request.method == 'POST':
        form = BranchForm(request.POST, business=business)
        if form.is_valid():
            branch = form.save(commit=False)
            branch.business = business
            if branch.is_main:
                Branch.objects.for_business(business).update(is_main=False)
            branch.save()
            messages.success(request, f'Branch "{branch.name}" established.')
            return redirect('branches:list')
    else:
        form = BranchForm(business=business)

    return render(request, 'branches/form.html', {
        'form': form,
        'page_title': 'Add New Branch — TRADECORE'
    })

@login_required
@business_required
@role_required('owner', 'admin')
def branch_edit(request, branch_id):
    business = request.business
    branch = get_object_or_404(Branch.objects.for_business(business), id=branch_id)

    if request.method == 'POST':
        form = BranchForm(request.POST, instance=branch, business=business)
        if form.is_valid():
            b = form.save(commit=False)
            if b.is_main:
                Branch.objects.for_business(business).exclude(id=b.id).update(is_main=False)
            b.save()
            messages.success(request, f'Branch "{branch.name}" updated.')
            return redirect('branches:list')
    else:
        form = BranchForm(instance=branch, business=business)

    return render(request, 'branches/form.html', {
        'form': form,
        'branch': branch,
        'page_title': f'Edit Branch — {branch.name}'
    })
