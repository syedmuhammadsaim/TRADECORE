from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from apps.accounts.permissions import role_required, business_required
from .models import SupportTicket, TicketReply
from .forms import SupportTicketForm, TicketReplyForm
from apps.audit.services import log_audit_event

@login_required
@business_required
def ticket_list(request):
    """List support tickets submitted for current business."""
    business = request.business
    tickets = SupportTicket.objects.filter(business=business).select_related('user').order_by('-created_at')

    status_filter = request.GET.get('status', '').strip()
    if status_filter:
        tickets = tickets.filter(status=status_filter)

    return render(request, 'support/list.html', {
        'business': business,
        'tickets': tickets,
        'status_filter': status_filter,
    })


@login_required
@business_required
def create_ticket(request):
    """Open a new support ticket."""
    business = request.business
    if request.method == 'POST':
        form = SupportTicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.business = business
            ticket.user = request.user
            ticket.save()

            log_audit_event(
                business=business,
                user=request.user,
                action='create',
                module='system',
                description=f"Created support ticket {ticket.ticket_number}: {ticket.subject}"
            )

            messages.success(request, f"Support ticket {ticket.ticket_number} created successfully! Our engineering team will respond shortly.")
            return redirect('support:detail', ticket_id=ticket.id)
    else:
        form = SupportTicketForm()

    return render(request, 'support/create.html', {
        'business': business,
        'form': form,
    })


@login_required
@business_required
def ticket_detail(request, ticket_id):
    """View ticket discussion thread and post reply."""
    business = request.business
    ticket = get_object_or_404(SupportTicket, id=ticket_id, business=business)
    replies = ticket.replies.select_related('user').all()

    if request.method == 'POST':
        if 'resolve_ticket' in request.POST:
            ticket.status = 'resolved'
            ticket.save(update_fields=['status'])
            messages.success(request, f"Ticket {ticket.ticket_number} marked as resolved.")
            return redirect('support:detail', ticket_id=ticket.id)

        form = TicketReplyForm(request.POST)
        if form.is_valid():
            reply = form.save(commit=False)
            reply.ticket = ticket
            reply.user = request.user
            reply.is_staff_reply = (request.user.is_platform_admin or request.user.is_superuser)
            reply.save()

            if ticket.status == 'resolved':
                ticket.status = 'in_progress'
                ticket.save(update_fields=['status'])

            messages.success(request, "Reply added to ticket.")
            return redirect('support:detail', ticket_id=ticket.id)
    else:
        form = TicketReplyForm()

    return render(request, 'support/detail.html', {
        'business': business,
        'ticket': ticket,
        'replies': replies,
        'form': form,
    })
