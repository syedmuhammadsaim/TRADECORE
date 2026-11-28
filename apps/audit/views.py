from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from apps.accounts.permissions import role_required, business_required
from .models import AuditLog

@login_required
@business_required
@role_required('owner', 'admin', 'manager')
def audit_log_list(request):
    """View tenant-isolated historical audit trail."""
    business = request.business
    
    query = request.GET.get('q', '').strip()
    module_filter = request.GET.get('module', '').strip()
    action_filter = request.GET.get('action', '').strip()

    logs = AuditLog.objects.filter(business=business).select_related('user')

    if query:
        logs = logs.filter(description__icontains=query)

    if module_filter:
        logs = logs.filter(module=module_filter)

    if action_filter:
        logs = logs.filter(action=action_filter)

    logs = logs[:200]  # Show recent 200 log items

    return render(request, 'audit/list.html', {
        'business': business,
        'logs': logs,
        'query': query,
        'module_filter': module_filter,
        'action_filter': action_filter,
        'modules': AuditLog.MODULE_CHOICES,
        'actions': AuditLog.ACTION_CHOICES,
    })
