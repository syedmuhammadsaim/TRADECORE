import time
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.subscriptions.models import Subscription, SubscriptionInvoice, BackgroundJobLog
from apps.notifications.models import Notification


class Command(BaseCommand):
    help = 'Process subscription renewals, trial expirations, grace periods, and expiry notifications'

    def handle(self, *args, **options):
        start = time.perf_counter()
        now = timezone.now()
        renewed = 0
        warned = 0
        suspended = 0

        try:
            # 1. Expiring within 3 days -> Send Notification
            soon = now + timedelta(days=3)
            expiring_subs = Subscription.objects.filter(
                status__in=['active', 'trialing'], end_date__lte=soon, end_date__gt=now
            ).select_related('business', 'plan')
            for sub in expiring_subs:
                owner_mem = sub.business.memberships.filter(is_owner=True).first()
                if owner_mem:
                    Notification.objects.create(
                        business=sub.business,
                        user=owner_mem.user,
                        title='Subscription Expiring Soon',
                        message=f'Your {sub.plan.name} plan expires in {sub.days_remaining} day(s).',
                        category='billing'
                    )
                    warned += 1

            # 2. Past end_date -> Auto-renew or enter 7-day Grace Period
            overdue_subs = Subscription.objects.filter(
                status__in=['active', 'trialing'], end_date__lt=now
            ).select_related('business', 'plan')
            for sub in overdue_subs:
                if sub.auto_renew and sub.plan.price_monthly > 0:
                    delta = timedelta(days=365 if sub.billing_cycle == 'yearly' else 30)
                    amt = sub.plan.price_yearly if sub.billing_cycle == 'yearly' else sub.plan.price_monthly
                    sub.end_date = now + delta
                    sub.status = 'active'
                    sub.save(update_fields=['end_date', 'status'])
                    inv_num = f"SUB-{now.strftime('%Y%m%d')}-{str(sub.id)[:6].upper()}"
                    SubscriptionInvoice.objects.create(
                        business=sub.business, subscription=sub, plan_name=sub.plan.name,
                        invoice_number=inv_num, amount=amt, billing_cycle=sub.billing_cycle,
                        status='paid', payment_method='Auto-Renewal'
                    )
                    renewed += 1
                else:
                    sub.status = 'past_due'
                    sub.grace_period_ends_at = now + timedelta(days=7)
                    sub.save(update_fields=['status', 'grace_period_ends_at'])

            # 3. Past grace period -> Mark expired & suspend tenant
            grace_expired = Subscription.objects.filter(
                status='past_due', grace_period_ends_at__lt=now
            ).select_related('business')
            for sub in grace_expired:
                sub.status = 'expired'
                sub.save(update_fields=['status'])
                sub.business.is_active = False
                sub.business.save(update_fields=['is_active'])
                suspended += 1

            elapsed = int((time.perf_counter() - start) * 1000)
            summary = f"Renewed: {renewed}, Warned: {warned}, Suspended: {suspended}"
            BackgroundJobLog.objects.create(
                job_name='process_subscriptions', status='success', duration_ms=elapsed, summary=summary
            )
            self.stdout.write(self.style.SUCCESS(f"Subscription cycle complete: {summary}"))
        except Exception as exc:
            elapsed = int((time.perf_counter() - start) * 1000)
            BackgroundJobLog.objects.create(
                job_name='process_subscriptions', status='failed', duration_ms=elapsed, error_message=str(exc)
            )
            raise
