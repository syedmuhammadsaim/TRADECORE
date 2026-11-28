from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect
from django.core.exceptions import PermissionDenied

ROLE_HIERARCHY = {
    'platform_admin': 100,
    'owner': 90,
    'admin': 80,
    'manager': 70,
    'accountant': 60,
    'inventory_manager': 50,
    'sales_staff': 40,
    'employee': 10,
}

def business_required(view_func):
    """Ensure user is authenticated and attached to an active business tenant"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        if not getattr(request, 'business', None):
            return redirect('businesses:onboarding')
        return view_func(request, *args, **kwargs)
    return _wrapped_view

def role_required(*allowed_roles):
    """Ensure user's active membership in current business has one of allowed roles"""
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            if request.user.is_superuser or request.user.is_platform_admin:
                return view_func(request, *args, **kwargs)
            
            membership = getattr(request, 'membership', None)
            if not membership or not membership.is_active:
                messages.error(request, 'You do not have an active membership in this business.')
                return redirect('accounts:login')
            
            if 'owner' in allowed_roles and membership.is_owner:
                return view_func(request, *args, **kwargs)
                
            if membership.role in allowed_roles:
                return view_func(request, *args, **kwargs)
                
            messages.error(request, 'You lack sufficient permissions to perform this action.')
            raise PermissionDenied
        return _wrapped_view
    return decorator
