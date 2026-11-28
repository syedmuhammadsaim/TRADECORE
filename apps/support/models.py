import uuid
from django.db import models
from django.utils import timezone
from apps.common.models import TimeStampedModel

class SupportTicket(TimeStampedModel):
    CATEGORY_CHOICES = (
        ('technical', 'Technical & Application Support'),
        ('billing', 'Billing & Subscriptions'),
        ('feature_request', 'Feature Request / Suggestion'),
        ('general', 'General Business Inquiry'),
    )

    PRIORITY_CHOICES = (
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent / Production Blocked'),
    )

    STATUS_CHOICES = (
        ('open', 'Open'),
        ('in_progress', 'In Progress'),
        ('resolved', 'Resolved'),
        ('closed', 'Closed'),
    )

    ticket_number = models.CharField(max_length=30, unique=True, db_index=True)
    business = models.ForeignKey(
        'businesses.Business',
        on_delete=models.CASCADE,
        related_name='support_tickets'
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='support_tickets'
    )
    subject = models.CharField(max_length=255)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='technical')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    description = models.TextField()

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"[{self.ticket_number}] {self.subject} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if not self.ticket_number:
            # Generate unique ticket number
            count = SupportTicket.objects.count() + 1001
            self.ticket_number = f"TC-TKT-{count}"
        super().save(*args, **kwargs)


class TicketReply(TimeStampedModel):
    ticket = models.ForeignKey(
        SupportTicket,
        on_delete=models.CASCADE,
        related_name='replies'
    )
    user = models.ForeignKey(
        'accounts.User',
        on_delete=models.CASCADE,
        related_name='ticket_replies'
    )
    message = models.TextField()
    is_staff_reply = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Reply on {self.ticket.ticket_number} by {self.user.email}"
