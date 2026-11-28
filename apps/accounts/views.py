from django.shortcuts import render, redirect
from django.contrib.auth import views as auth_views
from django.http import HttpResponse

def login_view(request):
    return render(request, 'accounts/login.html')

def register_view(request):
    return render(request, 'accounts/register.html')

def logout_view(request):
    return redirect('public:home')

def forgot_password_view(request):
    return render(request, 'accounts/forgot_password.html')

def reset_password_view(request):
    return render(request, 'accounts/reset_password.html')
