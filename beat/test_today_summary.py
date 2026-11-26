import datetime

from django.test import TestCase

from beat.models import JourneyRecord
from core.models import User
from registration.models import Employee, Enterprise


class TodaySummaryTestCase(TestCase):
    def test_summary_counts_present_and_pending(self):
        from django.utils import timezone

        user = User.objects.create_user(username="adm2", name="Adm", email="adm2@t.com", password="x", is_staff=True)
        enterprise = Enterprise.objects.create(name="Emp")
        a = Employee.objects.create(
            user=User.objects.create_user(username="a", name="A", email="a@t.com", password="x"), enterprise=enterprise
        )
        Employee.objects.create(
            user=User.objects.create_user(username="b", name="B", email="b@t.com", password="x"), enterprise=enterprise
        )
        JourneyRecord.objects.create(employee=a, date=timezone.localdate(), check_in=datetime.time(8, 0))
        self.client.force_login(user)
        response = self.client.get("/api/beat/journey_record/today_summary/")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual((body["employees"], body["present"], body["pending_checkout"], body["beats"]), (2, 1, 1, 1))

    def test_requires_authentication(self):
        self.assertEqual(self.client.get("/api/beat/journey_record/today_summary/").status_code, 401)
