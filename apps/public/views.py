"""Public marketing and informative website views"""
from django.shortcuts import render
from django.views.generic import TemplateView
from django.contrib import messages

def home(request):
    return render(request, 'public/home.html', {
        'page_title': 'TRADECORE — Enterprise Business Management SaaS Platform',
    })

def about(request):
    return render(request, 'public/about.html', {
        'page_title': 'About Us — TRADECORE Architecture & Mission',
    })

def features(request):
    return render(request, 'public/features.html', {
        'page_title': 'Enterprise Platform Features — TRADECORE',
    })

def solutions(request):
    return render(request, 'public/solutions.html', {
        'page_title': 'Business Management Solutions — TRADECORE',
    })

def industries(request):
    return render(request, 'public/industries.html', {
        'page_title': 'Supported Business Industries — TRADECORE',
    })

def pricing(request):
    return render(request, 'public/pricing.html', {
        'page_title': 'Transparent SaaS Pricing Plans — TRADECORE',
    })

def contact(request):
    if request.method == 'POST':
        messages.success(request, 'Thank you for reaching out. A TRADECORE enterprise advisor will get in touch shortly.')
    return render(request, 'public/contact.html', {
        'page_title': 'Contact & Enterprise Sales — TRADECORE',
    })

def help_centre(request):
    return render(request, 'public/help_centre.html', {
        'page_title': 'Help Centre & Documentation — TRADECORE',
    })

def faq(request):
    return render(request, 'public/faq.html', {
        'page_title': 'Frequently Asked Questions — TRADECORE',
    })

def privacy(request):
    return render(request, 'public/privacy.html', {
        'page_title': 'Privacy Policy — TRADECORE',
    })

def terms(request):
    return render(request, 'public/terms.html', {
        'page_title': 'Terms of Service — TRADECORE',
    })

def cookies_view(request):
    return render(request, 'public/cookies.html', {
        'page_title': 'Cookie Policy — TRADECORE',
    })
