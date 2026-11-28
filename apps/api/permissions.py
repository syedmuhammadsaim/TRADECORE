from rest_framework import permissions

class IsTenantMember(permissions.BasePermission):
    """
    Allows access only to authenticated users who belong to an active business.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        # Request must have an active business context
        return getattr(request, 'business', None) is not None
