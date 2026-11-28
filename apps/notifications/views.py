from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Q
from apps.accounts.permissions import business_required
from .models import Notification

@login_required
@business_required
def notification_list(request):
    business = request.business
    notifications = Notification.objects.for_business(business).filter(
        Q(user=request.user) | Q(user__isnull=True)
    )

    return render(request, 'notifications/list.html', {
        'notifications': notifications,
        'page_title': 'In-App Notifications — TRADECORE'
    })

@login_required
@business_required
def mark_read(request, notification_id):
    business = request.business
    notif = get_object_or_404(Notification.objects.for_business(business), id=notification_id)
    notif.is_read = True
    notif.save(update_fields=['is_read'])
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok'})
    if notif.action_url:
        return redirect(notif.action_url)
    return redirect('notifications:list')
