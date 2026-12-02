from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required

from .models import User, LoginHistory
from .totp import generate_totp_secret, verify_totp_token, generate_backup_codes


@login_required
def security_center(request):
    user = request.user
    if not user.totp_secret:
        user.totp_secret = generate_totp_secret()
        user.save(update_fields=['totp_secret'])

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'enable_2fa':
            code = request.POST.get('totp_code', '').strip()
            if verify_totp_token(user.totp_secret, code):
                user.is_2fa_enabled = True
                user.backup_codes = generate_backup_codes(6)
                user.save(update_fields=['is_2fa_enabled', 'backup_codes'])
                messages.success(request, 'Two-Factor Authentication (2FA) is now enabled. Save your backup codes!')
            else:
                messages.error(request, 'Invalid 6-digit authenticator code. Please try again.')
        elif action == 'disable_2fa':
            password = request.POST.get('confirm_password', '')
            if user.check_password(password):
                user.is_2fa_enabled = False
                user.backup_codes = []
                user.totp_secret = generate_totp_secret()
                user.save(update_fields=['is_2fa_enabled', 'backup_codes', 'totp_secret'])
                messages.warning(request, 'Two-Factor Authentication (2FA) has been disabled.')
            else:
                messages.error(request, 'Incorrect password. Cannot disable 2FA.')
        return redirect('accounts:security')

    otpauth_uri = f"otpauth://totp/TRADECORE:{user.email}?secret={user.totp_secret}&issuer=TRADECORE"
    history = LoginHistory.objects.filter(user=user)[:25]
    return render(request, 'accounts/security.html', {
        'otpauth_uri': otpauth_uri,
        'history': history,
        'page_title': 'Security & Two-Factor Authentication — TRADECORE'
    })


def verify_2fa_view(request):
    pending_id = request.session.get('pending_2fa_user_id')
    if not pending_id:
        return redirect('accounts:login')

    user = User.objects.filter(id=pending_id).first()
    if not user:
        return redirect('accounts:login')

    if request.method == 'POST':
        code = request.POST.get('code', '').strip()
        client_ip = getattr(request, 'client_ip', None) or request.META.get('REMOTE_ADDR')
        ua = request.META.get('HTTP_USER_AGENT', '')[:250]

        valid = verify_totp_token(user.totp_secret, code)
        if not valid and code.upper() in (user.backup_codes or []):
            valid = True
            codes = list(user.backup_codes)
            codes.remove(code.upper())
            user.backup_codes = codes
            user.save(update_fields=['backup_codes'])

        if valid:
            remember_me = request.session.pop('pending_2fa_remember', True)
            redirect_to = request.session.pop('pending_2fa_next', 'businesses:dashboard')
            request.session.pop('pending_2fa_user_id', None)

            LoginHistory.objects.create(
                user=user, email_attempted=user.email, ip_address=client_ip, user_agent=ua, status='success'
            )
            auth_login(request, user)
            if not remember_me:
                request.session.set_expiry(0)

            first_membership = user.memberships.filter(is_active=True).first()
            if first_membership:
                request.session['active_business_id'] = str(first_membership.business.id)
                return redirect(redirect_to)
            return redirect('businesses:onboarding')
        else:
            LoginHistory.objects.create(
                user=user, email_attempted=user.email, ip_address=client_ip, user_agent=ua, status='2fa_failed'
            )
            messages.error(request, 'Invalid 2FA verification code or backup code.')

    return render(request, 'accounts/verify_2fa.html', {
        'user_email': user.email,
        'page_title': 'Two-Factor Verification — TRADECORE'
    })
