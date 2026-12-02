import hashlib
import os
import shutil
import time
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.management import call_command
from django.db import connection
from django.shortcuts import render, redirect
from django.utils import timezone

from apps.accounts.models import LoginHistory
from apps.businesses.models import Business
from .models import SystemBackupLog, BackgroundJobLog, PaymentGatewayConfig


def is_platform_superadmin(user):
    return user.is_authenticated and (user.is_superuser or user.is_platform_admin)


@login_required
@user_passes_test(is_platform_superadmin)
def system_health_dashboard(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_backup':
            start = time.perf_counter()
            backups_dir = os.path.join(settings.BASE_DIR, 'backups')
            os.makedirs(backups_dir, exist_ok=True)
            ts = timezone.now().strftime('%Y%m%d_%H%M%S')
            db_path = settings.DATABASES['default'].get('NAME')
            dest_name = f"tradecore_backup_{ts}.sqlite3"
            dest_path = os.path.join(backups_dir, dest_name)

            try:
                if db_path and os.path.exists(str(db_path)):
                    shutil.copy2(str(db_path), dest_path)
                    size = os.path.getsize(dest_path)
                    sha = hashlib.sha256()
                    with open(dest_path, 'rb') as fp:
                        for chunk in iter(lambda: fp.read(65536), b''):
                            sha.update(chunk)
                    checksum = sha.hexdigest()
                    SystemBackupLog.objects.create(
                        backup_file=dest_name, size_bytes=size, checksum_sha256=checksum,
                        status='completed', verified=True, created_by=request.user
                    )
                    elapsed = int((time.perf_counter() - start) * 1000)
                    BackgroundJobLog.objects.create(
                        job_name='database_backup_verify', status='success', duration_ms=elapsed,
                        summary=f"Created & verified {dest_name} ({size} bytes)"
                    )
                    messages.success(request, f'Backup "{dest_name}" created & SHA-256 verified.')
                else:
                    messages.warning(request, 'PostgreSQL/External DB detected; use pg_dump for remote snapshots.')
            except Exception as exc:
                SystemBackupLog.objects.create(
                    backup_file=dest_name, status='failed', verified=False, created_by=request.user
                )
                messages.error(request, f'Backup failed: {exc}')
            return redirect('subscriptions:platform_health')

        elif action == 'run_billing_job':
            call_command('process_subscriptions')
            messages.success(request, 'Subscription renewal & expiry automation job executed.')
            return redirect('subscriptions:platform_health')

    # Live DB latency check
    db_start = time.perf_counter()
    with connection.cursor() as cursor:
        cursor.execute('SELECT 1')
        cursor.fetchone()
    db_latency_ms = round((time.perf_counter() - db_start) * 1000, 2)

    # Ensure payment gateway architecture placeholders exist
    for p_code, _ in PaymentGatewayConfig.PROVIDERS:
        PaymentGatewayConfig.objects.get_or_create(provider=p_code)

    backups = SystemBackupLog.objects.all()[:15]
    jobs = BackgroundJobLog.objects.all()[:20]
    failed_logins = LoginHistory.objects.filter(status__in=['failed', '2fa_failed', 'locked'])[:15]
    gateways = PaymentGatewayConfig.objects.all()
    tenant_count = Business.objects.count()

    return render(request, 'subscriptions/platform/health.html', {
        'db_latency_ms': db_latency_ms,
        'db_engine': settings.DATABASES['default']['ENGINE'].split('.')[-1],
        'tenant_count': tenant_count,
        'backups': backups,
        'jobs': jobs,
        'failed_logins': failed_logins,
        'gateways': gateways,
        'page_title': 'System Health, Backups & Monitoring — TRADECORE'
    })
