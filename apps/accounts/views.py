from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.conf import settings

from .models import User, LoginHistory
from .forms import (
    UserRegistrationForm,
    UserLoginForm,
    UserProfileForm,
    PasswordResetRequestForm,
    SetNewPasswordForm
)

def register_view(request):
    if request.user.is_authenticated:
        return redirect('businesses:dashboard')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            auth_login(request, user)
            messages.success(request, f'Welcome to TRADECORE, {user.first_name}! Let\'s configure your business.')
            return redirect('businesses:onboarding')
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('businesses:dashboard')

    redirect_to = request.GET.get('next', 'businesses:dashboard')

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            remember_me = form.cleaned_data.get('remember_me', True)

            # Check potential lock
            user_candidate = User.objects.filter(email=email).first()
            client_ip = getattr(request, 'client_ip', None) or request.META.get('REMOTE_ADDR')
            ua = request.META.get('HTTP_USER_AGENT', '')[:250]

            if user_candidate and user_candidate.failed_login_attempts >= 5:
                LoginHistory.objects.create(
                    user=user_candidate, email_attempted=email, ip_address=client_ip, user_agent=ua, status='locked'
                )
                messages.error(request, 'Account temporarily locked due to excessive failed attempts. Please reset your password.')
                return render(request, 'accounts/login.html', {'form': form})

            user = authenticate(request, username=email, password=password)
            if user is not None:
                if user.status == 'suspended':
                    messages.error(request, 'Your account is suspended. Please contact platform support.')
                    return render(request, 'accounts/login.html', {'form': form})

                user.failed_login_attempts = 0
                user.last_login_ip = client_ip
                user.save(update_fields=['failed_login_attempts', 'last_login_ip'])

                if user.is_2fa_enabled and user.totp_secret:
                    request.session['pending_2fa_user_id'] = str(user.id)
                    request.session['pending_2fa_remember'] = remember_me
                    request.session['pending_2fa_next'] = redirect_to
                    return redirect('accounts:verify_2fa')

                LoginHistory.objects.create(
                    user=user, email_attempted=email, ip_address=client_ip, user_agent=ua, status='success'
                )
                auth_login(request, user)

                if not remember_me:
                    request.session.set_expiry(0)  # Browser close

                # Resolve business
                first_membership = user.memberships.filter(is_active=True).first()
                if first_membership:
                    request.session['active_business_id'] = str(first_membership.business.id)
                    return redirect(redirect_to)
                else:
                    return redirect('businesses:onboarding')
            else:
                LoginHistory.objects.create(
                    user=user_candidate, email_attempted=email, ip_address=client_ip, user_agent=ua, status='failed'
                )
                if user_candidate:
                    user_candidate.failed_login_attempts += 1
                    user_candidate.save(update_fields=['failed_login_attempts'])
                messages.error(request, 'Invalid email address or password.')
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    messages.info(request, 'You have been successfully signed out.')
    return redirect('public:home')

@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile details have been updated.')
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})

@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = SetNewPasswordForm(request.POST)
        if form.is_valid():
            request.user.set_password(form.cleaned_data['new_password'])
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Your password has been changed successfully.')
            return redirect('accounts:profile')
    else:
        form = SetNewPasswordForm()

    return render(request, 'accounts/change_password.html', {'form': form})

def forgot_password_view(request):
    if request.method == 'POST':
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.get(email=email)
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = request.build_absolute_uri(f'/accounts/reset-password/{uid}/{token}/')
            
            # Send password reset instruction
            send_mail(
                subject='TRADECORE — Password Reset Request',
                message=f'Hello {user.first_name},\n\nClick the link below to reset your TRADECORE account password:\n{reset_url}\n\nIf you did not request this, please disregard this email.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=True,
            )
            messages.success(request, 'If an active account exists for that email, a password reset link has been dispatched.')
            return redirect('accounts:login')
    else:
        form = PasswordResetRequestForm()

    return render(request, 'accounts/forgot_password.html', {'form': form})

def reset_password_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        if request.method == 'POST':
            form = SetNewPasswordForm(request.POST)
            if form.is_valid():
                user.set_password(form.cleaned_data['new_password'])
                user.failed_login_attempts = 0
                user.save()
                messages.success(request, 'Password reset successful. You can now sign in with your new password.')
                return redirect('accounts:login')
        else:
            form = SetNewPasswordForm()
        return render(request, 'accounts/reset_password.html', {'form': form, 'valid_link': True})
    else:
        return render(request, 'accounts/reset_password.html', {'valid_link': False})
