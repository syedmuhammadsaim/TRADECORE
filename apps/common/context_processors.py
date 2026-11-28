from django.conf import settings

def app_context(request):
    current_business = getattr(request, 'business', None)
    current_membership = getattr(request, 'membership', None)
    return {
        'APP_NAME': 'TRADECORE',
        'APP_TAGLINE': 'One Platform. Every Business.',
        'current_business': current_business,
        'current_membership': current_membership,
        'is_dark_mode': request.COOKIES.get('tc_theme', 'light') == 'dark',
    }
