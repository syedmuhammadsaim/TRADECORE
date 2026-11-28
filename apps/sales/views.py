from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required
def pos_terminal(request):
    return render(request, 'sales/pos.html', {
        'page_title': 'Point of Sale (POS) — TRADECORE'
    })
