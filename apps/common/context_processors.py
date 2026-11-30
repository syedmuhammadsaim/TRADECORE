from django.conf import settings

def app_context(request):
    current_business = getattr(request, 'business', None)
    
    # Fallback resolution if request.business was not resolved
    if not current_business and hasattr(request, 'user') and request.user.is_authenticated:
        if hasattr(request.user, 'memberships'):
            membership = request.user.memberships.select_related('business').filter(is_active=True).first()
            if membership:
                current_business = membership.business
                request.business = current_business
        
        # Superadmin / platform fallback
        if not current_business:
            from apps.businesses.models import Business
            current_business = Business.objects.filter(is_active=True).first()
            if current_business:
                request.business = current_business

    current_membership = getattr(request, 'membership', None)
    
    return {
        'APP_NAME': 'TRADECORE',
        'APP_TAGLINE': 'One Platform. Every Business.',
        'current_business': current_business,
        'business': current_business,
        'current_membership': current_membership,
        'is_dark_mode': request.COOKIES.get('tc_theme', 'light') == 'dark',
    }
