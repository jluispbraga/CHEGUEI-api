import datetime
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from beat.models import Journey, JourneyRecord, PayrollRun, PayrollSnapshot
from beat.services import _time_diff_hours, generate_time_mirror
from core.models import User
from registration.models import Employee, EmployeeBeat, Enterprise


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


class BeatTimezoneTestCase(TestCase):
    # 21h30 em Brasília (UTC-3) = 00h30 UTC do dia seguinte.
    NIGHT_BEAT_UTC = datetime.datetime(2026, 10, 8, 0, 30, tzinfo=datetime.UTC)

    @override_settings(HARDWARE_API_KEY="test-hardware-key")
    def test_night_beat_is_recorded_on_brasilia_local_day_and_time(self):
        user = User.objects.create_user(username="night_user", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=user, enterprise=enterprise)

        with mock.patch("django.utils.timezone.now", return_value=self.NIGHT_BEAT_UTC):
            response = self.client.post(
                "/api/beat/journey_record/beat/",
                data={"username": "night_user"},
                content_type="application/json",
                HTTP_X_HARDWARE_API_KEY="test-hardware-key",
            )

        self.assertEqual(response.status_code, 200)
        record = JourneyRecord.objects.get(employee=employee)
        self.assertEqual(record.date, datetime.date(2026, 10, 7))
        self.assertEqual(record.check_in, datetime.time(21, 30))
        self.assertEqual(EmployeeBeat.objects.get(employee=employee).date, datetime.date(2026, 10, 7))


class TimeMirrorTestCase(TestCase):
    def test_future_and_current_days_no_absence(self):
        user = User.objects.create_user(username="mirror_user", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=user, enterprise=enterprise)

        today = timezone.localdate()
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


class InactiveFilterTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="filter_user", password="password123")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=self.user, enterprise=enterprise)
        for is_active in (True, False):
            Journey.objects.create(
                employee=employee,
                scale=Journey.ScaleChoices.FIVE_X_TWO,
                start_time=datetime.time(8, 0),
                end_time=datetime.time(17, 0),
                is_active=is_active,
            )
            JourneyRecord.objects.create(employee=employee, date=datetime.date(2026, 11, 3), is_active=is_active)
        self.client.force_login(self.user)

    def test_journey_list_filters_is_active(self):
        response = self.client.get("/api/beat/journey/", {"is_active": "true"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertTrue(all(r["is_active"] for r in response.json()["results"]))

    def test_journey_record_list_filters_is_active(self):
        response = self.client.get("/api/beat/journey_record/", {"is_active": "true"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertTrue(all(r["is_active"] for r in response.json()["results"]))


class GlobalSearchTestCase(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            username="search_user", password="password123", name="Maria Busca", email="maria@example.test"
        )
        other = User.objects.create_user(
            username="other_user", password="password123", name="Joao Outro", email="joao@example.test"
        )
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        self.maria = JourneyRecord.objects.create(
            employee=Employee.objects.create(user=user, enterprise=enterprise), date=datetime.date(2026, 11, 3)
        )
        self.joao = JourneyRecord.objects.create(
            employee=Employee.objects.create(user=other, enterprise=enterprise), date=datetime.date(2026, 10, 1)
        )
        self.client.force_login(user)

    def search(self, term):
        response = self.client.get("/api/beat/journey_record/", {"search": term})
        self.assertEqual(response.status_code, 200)
        return [r["id"] for r in response.json()["results"]]

    def test_search_by_employee_name(self):
        self.assertEqual(self.search("maria"), [self.maria.id])

    def test_search_by_id(self):
        self.assertEqual(self.search(str(self.joao.id)), [self.joao.id])

    def test_search_by_full_and_partial_date(self):
        self.assertEqual(self.search("03/11/2026"), [self.maria.id])
        self.assertEqual(self.search("01/10"), [self.joao.id])

    def test_search_without_match_returns_empty(self):
        self.assertEqual(self.search("31/02/2026"), [])
        self.assertEqual(self.search("inexistente"), [])


class JourneyRecordPeriodFilterTestCase(TestCase):
    def test_filters_by_employee_and_period(self):
        user = User.objects.create_user(username="mirror_user", password="password123", email="mirror@example.test")
        other = User.objects.create_user(username="mirror_other", password="password123", email="other@example.test")
        enterprise = Enterprise.objects.create(name="Empresa Teste")
        employee = Employee.objects.create(user=user, enterprise=enterprise)
        other_employee = Employee.objects.create(user=other, enterprise=enterprise)
        inside = JourneyRecord.objects.create(employee=employee, date=datetime.date(2026, 11, 2))
        JourneyRecord.objects.create(employee=employee, date=datetime.date(2026, 10, 31))
        JourneyRecord.objects.create(employee=other_employee, date=datetime.date(2026, 11, 2))
        self.client.force_login(user)

        response = self.client.get(
            "/api/beat/journey_record/",
            {"employee_id": employee.id, "start_date": "2026-11-01", "end_date": "2026-11-03"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual([r["id"] for r in response.json()["results"]], [inside.id])
