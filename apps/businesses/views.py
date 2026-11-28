from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

@login_required
def dashboard(request):
    return render(request, 'dashboard/index.html', {
        'page_title': 'Enterprise Dashboard — TRADECORE'
    })

@login_required
def onboarding(request):
    return render(request, 'businesses/onboarding.html', {
        'page_title': 'Business Onboarding Setup — TRADECORE'
    })
