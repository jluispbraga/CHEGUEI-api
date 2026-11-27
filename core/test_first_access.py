from django.test import TestCase

from core.models import User


class FirstAccessTestCase(TestCase):
    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.admin = User.objects.create_user(username="adm", name="Adm", password="x", is_staff=True)
        self.target = User.objects.create_user(username="novo", name="Novo", password="x", email="novo@x.com")

    def _link_token(self):
        from django.core import mail

        self.client.force_login(self.admin)
        response = self.client.post(f"/api/core/user/{self.target.id}/first_access_link/")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("token", str(response.json()))
        self.client.logout()
        return mail.outbox[-1].body.split("token=")[1].split()[0]

    def test_only_admin_generates_link(self):
        self.client.force_login(self.target)
        self.assertEqual(self.client.post(f"/api/core/user/{self.target.id}/first_access_link/").status_code, 403)

    def test_token_sets_password_once(self):
        token = self._link_token()
        body = {"token": token, "password": "Senha-forte-9271"}
        self.assertEqual(
            self.client.post("/api/core/user/first_access/", body, content_type="application/json").status_code, 200
        )
        self.target.refresh_from_db()
        self.assertTrue(self.target.check_password("Senha-forte-9271"))
        again = self.client.post("/api/core/user/first_access/", body, content_type="application/json")
        self.assertEqual(again.status_code, 400)

    def test_invalid_token_and_weak_password(self):
        bad = self.client.post(
            "/api/core/user/first_access/",
            {"token": "x", "password": "Senha-forte-9271"},
            content_type="application/json",
        )
        self.assertEqual(bad.status_code, 400)
        token = self._link_token()
        weak = self.client.post(
            "/api/core/user/first_access/", {"token": token, "password": "123"}, content_type="application/json"
        )
        self.assertEqual(weak.status_code, 400)
