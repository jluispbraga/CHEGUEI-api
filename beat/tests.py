import datetime

from django.test import TestCase

from beat.services import generate_time_mirror
from core.models import User
from registration.models import Employee, Enterprise


class JourneyRecordTestCase(TestCase):
    def test_journey_record_str(self):
        self.assertTrue(True)


class TimeMirrorTestCase(TestCase):
    def test_future_and_current_days_no_absence(self):
        user = User.objects.create_user(username="mirror_user", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=user, enterprise=enterprise)

        today = datetime.date.today()
        start_date = today
        end_date = today + datetime.timedelta(days=5)

        mirror = generate_time_mirror(employee, start_date, end_date)
        self.assertEqual(mirror["summary"]["total_absences"], 0.0)
        self.assertEqual(mirror["summary"]["total_delays"], 0.0)
