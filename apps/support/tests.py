from django.test import TestCase, Client
from django.urls import reverse
from apps.accounts.models import User
from apps.businesses.models import Business, BusinessMembership
from apps.support.models import SupportTicket, TicketReply

class SupportCentreTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            email='support_user@acme.com',
            password='Password123!',
            first_name='Support',
            last_name='Seeker'
        )
        self.business = Business.objects.create(name='Support Enterprise', slug='support-enterprise')
        BusinessMembership.objects.create(user=self.user, business=self.business, role='owner', is_owner=True)

    def test_ticket_creation_and_reply(self):
        self.client.force_login(self.user)
        session = self.client.session
        session['active_business_id'] = str(self.business.id)
        session.save()

        # 1. Open Ticket
        post_data = {
            'subject': 'Assistance with Barcode Scanner Integration',
            'category': 'technical',
            'priority': 'medium',
            'description': 'We need advice on Bluetooth HID barcode scanners for the POS terminal.'
        }
        response = self.client.post(reverse('support:create'), data=post_data, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(SupportTicket.objects.filter(business=self.business).count(), 1)
        ticket = SupportTicket.objects.first()
        self.assertTrue(ticket.ticket_number.startswith('TC-TKT-'))

        # 2. Add Reply
        reply_response = self.client.post(
            reverse('support:detail', kwargs={'ticket_id': ticket.id}),
            data={'message': 'Model is Zebra DS2208 scanner.'},
            follow=True
        )
        self.assertEqual(reply_response.status_code, 200)
        self.assertEqual(ticket.replies.count(), 1)
        self.assertEqual(ticket.replies.first().message, 'Model is Zebra DS2208 scanner.')

        # 3. Mark Resolved
        resolve_response = self.client.post(
            reverse('support:detail', kwargs={'ticket_id': ticket.id}),
            data={'resolve_ticket': '1'},
            follow=True
        )
        self.assertEqual(resolve_response.status_code, 200)
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, 'resolved')
