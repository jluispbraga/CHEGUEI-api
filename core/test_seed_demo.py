import os
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from beat.models import JourneyRecord
from core.models import User
from registration.models import Employee

ENV = {"DEMO_ADMIN_PASSWORD": "Admin-teste-4821", "DEMO_EMPLOYEE_PASSWORD": "Func-teste-4821"}


class SeedDemoTestCase(TestCase):
    def test_requires_passwords(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            for key in ENV:
                os.environ.pop(key, None)
            with self.assertRaises(CommandError):
                call_command("seed_demo")

    def test_seed_is_idempotent_and_employee_can_log_in(self):
        with mock.patch.dict(os.environ, ENV):
            call_command("seed_demo")
            first = JourneyRecord.objects.count()
            call_command("seed_demo")
        self.assertEqual(JourneyRecord.objects.count(), first)
        self.assertEqual(Employee.objects.count(), 2)
        self.assertTrue(User.objects.get(username="admin").is_superuser)
        response = self.client.post(
            "/api/registration/employee/login/",
            {"username": "maria", "password": ENV["DEMO_EMPLOYEE_PASSWORD"]},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
