from django.test import TestCase


class PublicLeadTestCase(TestCase):
    url = "/api/public/lead/"
    payload = {
        "name": "Maria",
        "email": "maria@empresa.com",
        "company": "Empresa",
        "message": "Quero uma demo",
        "consent": True,
    }

    def setUp(self):
        from django.core.cache import cache

        cache.clear()

    def test_anonymous_can_create_lead(self):
        from core.models import Lead

        response = self.client.post(self.url, self.payload, content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Lead.objects.count(), 1)

    def test_requires_consent(self):
        from core.models import Lead

        response = self.client.post(self.url, {**self.payload, "consent": False}, content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Lead.objects.count(), 0)

    def test_invalid_email_rejected(self):
        response = self.client.post(self.url, {**self.payload, "email": "x"}, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_honeypot_discards_silently(self):
        from core.models import Lead

        response = self.client.post(
            self.url, {**self.payload, "website": "http://spam"}, content_type="application/json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Lead.objects.count(), 0)

    def test_rate_limited(self):
        for _ in range(5):
            self.client.post(self.url, self.payload, content_type="application/json")
        response = self.client.post(self.url, self.payload, content_type="application/json")
        self.assertEqual(response.status_code, 429)

    def test_listing_not_exposed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
