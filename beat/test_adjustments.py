import datetime

from django.test import TestCase

from beat.models import JourneyRecord
from core.models import User
from registration.models import Employee, Enterprise


class ManualAdjustmentTestCase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="adm", name="Adm", password="x", is_staff=True, email="a@a.com")
        enterprise = Enterprise.objects.create(name="Emp")
        user = User.objects.create_user(username="func", name="Func", password="x")
        self.employee = Employee.objects.create(user=user, enterprise=enterprise)
        self.client.force_login(self.admin)
        self.url = "/api/beat/journey_record/"

    def _create(self, **extra):
        body = {"employee": self.employee.id, "date": "2026-11-10", "check_in": "08:00:00", **extra}
        return self.client.post(self.url, body, content_type="application/json")

    def test_create_requires_justification(self):
        self.assertEqual(self._create().status_code, 400)
        self.assertEqual(self._create(justification="  ab ").status_code, 400)
        self.assertEqual(self._create(justification="Esqueceu de bater").status_code, 201)

    def test_update_records_history(self):
        record_id = self._create(justification="Lançamento manual").json()["id"]
        no_reason = self.client.patch(f"{self.url}{record_id}/", {"check_out": "17:00:00"}, content_type="application/json")
        self.assertEqual(no_reason.status_code, 400)
        ok = self.client.patch(
            f"{self.url}{record_id}/",
            {"check_out": "17:00:00", "justification": "Terminal fora do ar"},
            content_type="application/json",
        )
        self.assertEqual(ok.status_code, 200)
        history = self.client.get(f"{self.url}{record_id}/history/").json()
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["justification"], "Terminal fora do ar")
        self.assertEqual(history[0]["author"], "Adm")
        self.assertEqual(history[0]["changes"]["check_out"], {"from": None, "to": "17:00:00"})


