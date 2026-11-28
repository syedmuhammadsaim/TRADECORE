from django.test import TestCase, Client
from django.urls import reverse

class PublicWebsiteViewsTestCase(TestCase):
    def setUp(self):
        self.client = Client()

    def test_all_public_pages_return_200(self):
        url_names = [
            'home',
            'about',
            'features',
            'solutions',
            'industries',
            'pricing',
            'contact',
            'help_centre',
            'faq',
            'privacy',
            'terms',
            'cookies',
        ]
        for name in url_names:
            url = reverse(f'public:{name}')
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, f"Page public:{name} returned status {response.status_code}")
            self.assertContains(response, 'TRADECORE')

    def test_contact_form_submission(self):
        url = reverse('public:contact')
        response = self.client.post(url, {
            'name': 'Test User',
            'email': 'test@example.com',
            'business_name': 'Test Corp',
            'sales_volume': '10k_50k',
            'message': 'Testing enterprise contact submission.',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Thank you for reaching out')
