"""Tenant resolution and isolation middleware"""

class TenantMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.business = None
        request.membership = None
        
        if request.user.is_authenticated:
            # Active business id from session if switched or first membership
            active_business_id = request.session.get('active_business_id')
            if hasattr(request.user, 'memberships'):
                memberships = request.user.memberships.select_related('business').filter(is_active=True)
                if active_business_id:
                    membership = memberships.filter(business_id=active_business_id).first()
                else:
                    membership = memberships.first()
                
                if membership:
                    request.business = membership.business
                    request.membership = membership
                    if not active_business_id:
                        request.session['active_business_id'] = str(membership.business.id)
                        
        response = self.get_response(request)
        return response
