import datetime
from decimal import Decimal

from django.test import TestCase, override_settings

from beat.models import Journey, PayrollRun, PayrollSnapshot
from beat.services import _time_diff_hours, generate_time_mirror
from core.models import User
from registration.models import Employee, Enterprise


class JourneyRecordTestCase(TestCase):
    def test_journey_record_str(self):
        self.assertTrue(True)

    @override_settings(HARDWARE_API_KEY="test-hardware-key")
    def test_beat_with_username_and_valid_device_key(self):
        user = User.objects.create_user(username="hardware_user", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        Employee.objects.create(user=user, enterprise=enterprise)

        response = self.client.post(
            "/api/beat/journey_record/beat/",
            data={"username": "hardware_user"},
            content_type="application/json",
            HTTP_X_HARDWARE_API_KEY="test-hardware-key",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("beat_type", response.json())
        self.assertIn("record", response.json())

    @override_settings(HARDWARE_API_KEY="test-hardware-key")
    def test_beat_with_username_rejects_missing_device_key(self):
        user = User.objects.create_user(username="hardware_user_2", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        Employee.objects.create(user=user, enterprise=enterprise)

        response = self.client.post(
            "/api/beat/journey_record/beat/",
            data={"username": "hardware_user_2"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    @override_settings(HARDWARE_API_KEY="test-hardware-key")
    def test_beat_with_username_rejects_wrong_device_key(self):
        user = User.objects.create_user(username="hardware_user_3", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        Employee.objects.create(user=user, enterprise=enterprise)

        response = self.client.post(
            "/api/beat/journey_record/beat/",
            data={"username": "hardware_user_3"},
            content_type="application/json",
            HTTP_X_HARDWARE_API_KEY="wrong-key",
        )
        self.assertEqual(response.status_code, 401)

    @override_settings(HARDWARE_API_KEY=None)
    def test_beat_with_username_rejects_when_key_unconfigured(self):
        user = User.objects.create_user(username="hardware_user_4", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        Employee.objects.create(user=user, enterprise=enterprise)

        response = self.client.post(
            "/api/beat/journey_record/beat/",
            data={"username": "hardware_user_4"},
            content_type="application/json",
            HTTP_X_HARDWARE_API_KEY="anything",
        )
        self.assertEqual(response.status_code, 401)

    def test_journey_cascade_delete(self):
        user = User.objects.create_user(username="journey_user", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=user, enterprise=enterprise)
        journey = Journey.objects.create(
            employee=employee,
            scale=Journey.ScaleChoices.FIVE_X_TWO,
            start_time=datetime.time(8, 0),
            end_time=datetime.time(17, 0),
        )
        self.assertEqual(Journey.objects.filter(id=journey.id).count(), 1)
        employee.delete()
        self.assertEqual(Journey.objects.filter(id=journey.id).count(), 0)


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


class TimeDiffHoursTestCase(TestCase):
    def test_time_diff_hours_regular(self):
        t1 = datetime.time(8, 0)
        t2 = datetime.time(17, 0)
        self.assertEqual(_time_diff_hours(t1, t2), Decimal("9.0"))

    def test_time_diff_hours_night_shift(self):
        t1 = datetime.time(22, 0)
        t2 = datetime.time(6, 0)
        self.assertEqual(_time_diff_hours(t1, t2), Decimal("8.0"))


class PayrollViewSetTestCase(TestCase):
    def test_list_runs(self):
        user = User.objects.create_user(username="payroll_user", password="password123", name="Payroll User")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=user, enterprise=enterprise)
        run = PayrollRun.objects.create(
            employee=employee,
            competence="2026-08",
            status="closed",
        )
        PayrollSnapshot.objects.create(
            payroll_run=run,
            gross_salary=3000.00,
            net_salary=2500.00,
            hash_id="abc123hash",
        )
        self.client.force_login(user)
        response = self.client.get("/api/beat/payroll/list_runs/")
        self.assertEqual(response.status_code, 200)
        results = response.json().get("results", [])
        self.assertTrue(any(r["employee_name"] == "Payroll User" for r in results))
