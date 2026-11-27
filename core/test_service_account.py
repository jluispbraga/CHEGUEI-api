import datetime

from django.contrib.auth import authenticate
from django.test import TestCase
from rest_framework.authtoken.models import Token

from beat.models import JourneyRecord
from core.models import User
from core.service_account import SERVICE_USERNAME, ensure_service_account
from registration.models import Employee, Enterprise


class ServiceAccountTestCase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="adm", name="Adm", email="adm@t.com", password="x", is_staff=True, is_superuser=True
        )
        self.client.force_login(self.admin)

    def test_created_automatically_after_migrate_without_usable_password(self):
        user = User.objects.get(username=SERVICE_USERNAME)
        self.assertFalse(user.has_usable_password())
        self.assertIsNone(authenticate(username=SERVICE_USERNAME, password="Terminal#2711"))
        login = self.client.post(
            "/api/core/user/login/", {"username": SERVICE_USERNAME, "password": ""}, content_type="application/json"
        )
        self.assertEqual(login.status_code, 400)
        self.assertTrue(Token.objects.filter(user=user).exists())

    def test_ensure_is_idempotent_and_keeps_token(self):
        key = Token.objects.get(user__username=SERVICE_USERNAME).key
        ensure_service_account()
        ensure_service_account()
        self.assertEqual(User.objects.filter(username=SERVICE_USERNAME).count(), 1)
        self.assertEqual(Token.objects.get(user__username=SERVICE_USERNAME).key, key)

    def test_token_comes_from_environment_when_defined(self):
        from unittest import mock

        with mock.patch.dict("os.environ", {"HARDWARE_SERVICE_TOKEN": "a" * 40}):
            ensure_service_account()
        self.assertEqual(Token.objects.get(user__username=SERVICE_USERNAME).key, "a" * 40)

    def test_hidden_from_user_list_search_detail_and_filters(self):
        service = User.objects.get(username=SERVICE_USERNAME)
        for query in ("", "?search=Terminal", "?search=hardware", "?username=hardware_terminal", "?is_active=true"):
            body = self.client.get(f"/api/core/user/{query}").json()
            usernames = [u["username"] for u in body["results"]]
            self.assertNotIn(SERVICE_USERNAME, usernames, query)
        self.assertEqual(self.client.get(f"/api/core/user/{service.id}/").status_code, 404)

    def test_service_token_still_authenticates(self):
        key = Token.objects.get(user__username=SERVICE_USERNAME).key
        response = self.client.get("/api/core/user/", HTTP_AUTHORIZATION=f"Token {key}")
        self.assertEqual(response.status_code, 200)

    def test_never_shows_up_in_employees_or_records(self):
        enterprise = Enterprise.objects.create(name="Emp")
        user = User.objects.create_user(username="func", name="Func", email="f@t.com", password="x")
        employee = Employee.objects.create(user=user, enterprise=enterprise)
        JourneyRecord.objects.create(employee=employee, date=datetime.date(2026, 11, 2))
        self.assertNotIn("Terminal", str(self.client.get("/api/registration/employee/?expand=user").json()))
        self.assertNotIn("Terminal", str(self.client.get("/api/beat/journey_record/?expand=employee.user").json()))
        self.assertNotIn("hardware_terminal", str(self.client.get("/api/beat/journey_record/absences/").json()))
