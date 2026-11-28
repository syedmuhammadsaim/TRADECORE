from .models import AuditLog

def log_audit_event(business, user, action, module, description, ip_address=None):
    """
    Standardized helper to write an immutable audit trail entry for tenant activity.
    """
    if not business:
        return None
        
    return AuditLog.objects.create(
        business=business,
        user=user if (user and user.is_authenticated) else None,
        action=action,
        module=module,
        description=description,
        ip_address=ip_address
    )
