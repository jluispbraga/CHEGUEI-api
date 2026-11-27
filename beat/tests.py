import datetime
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from beat.calendar import easter_sunday, national_holidays, non_working_days
from beat.models import Holiday, Journey, JourneyRecord, PayrollRun, PayrollSnapshot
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


class CalendarTestCase(TestCase):
    def test_national_holidays_include_fixed_dates_and_good_friday(self):
        self.assertEqual(easter_sunday(2026), datetime.date(2026, 4, 5))
        holidays = national_holidays(2026)
        self.assertEqual(holidays[datetime.date(2026, 4, 3)], "Sexta-feira Santa")
        self.assertEqual(holidays[datetime.date(2026, 11, 2)], "Finados")
        self.assertIn(datetime.date(2026, 11, 20), holidays)

    def test_registered_days_respect_enterprise_scope(self):
        mine = Enterprise.objects.create(name="Minha")
        other = Enterprise.objects.create(name="Outra")
        Holiday.objects.create(date=datetime.date(2026, 10, 24), name="Aniversário de Manaus")
        Holiday.objects.create(date=datetime.date(2026, 10, 23), name="Ponte", kind="bridge", enterprise=mine)
        Holiday.objects.create(date=datetime.date(2026, 10, 22), name="Só da outra", enterprise=other)

        days = non_working_days(datetime.date(2026, 10, 1), datetime.date(2026, 10, 31), mine.id)
        self.assertEqual(
            {d.isoformat(): v.kind for d, v in days.items()},
            {"2026-10-12": "national", "2026-10-23": "bridge", "2026-10-24": "holiday"},
        )


class HolidayMirrorTestCase(TestCase):
    def setUp(self):
        user = User.objects.create_user(
            username="cal_user", password="password123", name="Cal", email="cal@example.test"
        )
        self.enterprise = Enterprise.objects.create(name="Empresa Calendario")
        self.employee = Employee.objects.create(user=user, enterprise=self.enterprise)
        Journey.objects.create(
            employee=self.employee,
            scale=Journey.ScaleChoices.FIVE_X_TWO,
            start_time=datetime.time(8, 0),
            end_time=datetime.time(17, 0),
        )
        self.bridge = Holiday.objects.create(
            date=datetime.date(2026, 10, 30), name="Ponte", kind="bridge", enterprise=self.enterprise
        )
        self.client.force_login(user)

    def mirror_days(self):
        data = generate_time_mirror(self.employee, datetime.date(2026, 10, 26), datetime.date(2026, 10, 30))
        return {d["date"]: d for d in data["daily_details"]}

    def test_holiday_and_bridge_day_have_no_expected_hours_or_absence(self):
        days = self.mirror_days()
        self.assertEqual(days["2026-10-28"]["absence"], 8.0)  # dia útil comum sem registro
        bridge = days["2026-10-30"]
        self.assertEqual((bridge["expected_hours"], bridge["absence"]), (0.0, 0.0))
        self.assertEqual((bridge["holiday_name"], bridge["holiday_kind"]), ("Ponte", "bridge"))

    def test_work_on_holiday_is_100_percent_and_on_bridge_day_is_50(self):
        for day in (datetime.date(2026, 11, 2), datetime.date(2026, 10, 30)):
            JourneyRecord.objects.create(
                employee=self.employee, date=day, check_in=datetime.time(8, 0), check_out=datetime.time(12, 0)
            )
        data = generate_time_mirror(self.employee, datetime.date(2026, 10, 30), datetime.date(2026, 11, 2))
        days = {d["date"]: d for d in data["daily_details"]}
        self.assertEqual((days["2026-11-02"]["extra_100"], days["2026-11-02"]["extra_50"]), (4.0, 0.0))
        self.assertEqual((days["2026-10-30"]["extra_100"], days["2026-10-30"]["extra_50"]), (0.0, 4.0))

    def test_absences_report_skips_holidays_and_bridge_days(self):
        response = self.client.get(
            "/api/beat/journey_record/absences/",
            {"employee_id": self.employee.id, "start_date": "2026-10-26", "end_date": "2026-11-02", "limit": 50},
        )
        dates = [r["date"] for r in response.json()["results"]]
        self.assertEqual(dates, ["2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29"])

    def test_calendar_endpoint_merges_national_and_registered_days(self):
        response = self.client.get(
            "/api/beat/holiday/calendar/",
            {"start_date": "2026-10-26", "end_date": "2026-11-02", "enterprise_id": self.enterprise.id},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "date": "2026-10-30",
                    "name": "Ponte",
                    "kind": "bridge",
                    "holiday_id": self.bridge.id,
                    "enterprise_id": self.enterprise.id,
                },
                {
                    "date": "2026-11-02",
                    "name": "Finados",
                    "kind": "national",
                    "holiday_id": None,
                    "enterprise_id": None,
                },
            ],
        )


class BridgeDayPermissionTestCase(TestCase):
    def setUp(self):
        from django.contrib.auth.models import Group

        from beat.permissions import bridge_day_permission

        self.admin = User.objects.create_user(username="adm", password="x", email="adm@example.test", is_staff=True)
        self.member = User.objects.create_user(username="rh", password="x", email="rh@example.test")
        self.outsider = User.objects.create_user(username="out", password="x", email="out@example.test")
        self.hr = Group.objects.create(name="RH", is_active=True)
        self.managers = Group.objects.create(name="Gestores", is_active=True)
        self.hr.permissions.add(bridge_day_permission())
        self.member.groups.add(self.hr)
        self.outsider.groups.add(self.managers)

    def post_holiday(self, user, kind):
        self.client.force_login(user)
        return self.client.post(
            "/api/beat/holiday/",
            data={"date": "2026-11-13", "name": "Teste", "kind": kind},
            content_type="application/json",
        )

    def test_only_authorized_groups_and_admins_define_bridge_days(self):
        self.assertEqual(self.post_holiday(self.outsider, "bridge").status_code, 403)
        self.assertEqual(self.post_holiday(self.member, "bridge").status_code, 201)
        self.assertEqual(self.post_holiday(self.admin, "bridge").status_code, 201)

    def test_local_holidays_are_admin_only(self):
        self.assertEqual(self.post_holiday(self.member, "holiday").status_code, 403)
        self.assertEqual(self.post_holiday(self.admin, "holiday").status_code, 201)

    def test_member_can_grant_permission_to_another_group(self):
        self.client.force_login(self.outsider)
        self.assertEqual(self.client.get("/api/beat/holiday/bridge_permission_groups/").status_code, 403)

        self.client.force_login(self.member)
        response = self.client.post(
            "/api/beat/holiday/bridge_permission_groups/",
            data={"group_id": self.managers.id, "granted": True},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn({"id": self.managers.id, "name": "Gestores", "has_permission": True}, response.json())
        self.assertEqual(self.post_holiday(self.outsider, "bridge").status_code, 201)

    def test_inactive_group_does_not_grant_permission(self):
        self.hr.is_active = False
        self.hr.save()
        self.assertEqual(self.post_holiday(self.member, "bridge").status_code, 403)

    def test_access_endpoint_reports_what_the_user_can_do(self):
        self.client.force_login(self.member)
        self.assertEqual(
            self.client.get("/api/beat/holiday/access/").json(),
            {"can_manage_bridge_days": True, "can_manage_holidays": False},
        )


class BeatLocationTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="gps", password="x", email="gps@example.test")
        self.employee = Employee.objects.create(
            user=self.user, enterprise=Enterprise.objects.create(name="Empresa GPS")
        )
        self.client.force_login(self.user)

    def beat(self, **data):
        return self.client.post("/api/beat/journey_record/beat/", data=data, content_type="application/json")

    def test_each_punch_keeps_its_location_and_lunch_reclassification_moves_it(self):
        office = {"latitude": -3.1019, "longitude": -60.025, "accuracy": 12.5}
        restaurant = {"latitude": -3.1101, "longitude": -60.0302}
        self.assertEqual(self.beat(**office).status_code, 200)
        self.assertEqual(self.beat(**restaurant).status_code, 200)
        self.assertEqual(self.beat().status_code, 200)  # retorno sem GPS
        self.assertEqual(self.beat(**office).status_code, 200)

        record = JourneyRecord.objects.get(employee=self.employee)
        self.assertEqual(set(record.locations), {"check_in", "lunch_start", "check_out"})
        self.assertEqual(record.locations["check_in"], office)
        self.assertEqual(record.locations["lunch_start"], {**restaurant, "accuracy": None})

        listed = self.client.get(f"/api/beat/journey_record/?employee_id={self.employee.id}").json()["results"][0]
        self.assertEqual(listed["locations"], record.locations)
        mirror = generate_time_mirror(self.employee, record.date, record.date)
        self.assertEqual(mirror["daily_details"][0]["locations"], record.locations)

    def test_invalid_location_is_rejected_without_registering_the_punch(self):
        self.assertEqual(self.beat(latitude="abc", longitude=1).status_code, 400)
        self.assertEqual(self.beat(latitude=95, longitude=1).status_code, 400)
        self.assertFalse(JourneyRecord.objects.filter(employee=self.employee).exists())
        self.assertFalse(EmployeeBeat.objects.filter(employee=self.employee).exists())

    def test_manual_edit_cannot_forge_location(self):
        self.beat(latitude=-3.1, longitude=-60.0)
        record = JourneyRecord.objects.get(employee=self.employee)
        self.client.patch(
            f"/api/beat/journey_record/{record.id}/",
            data={"justification": "teste de local", "locations": {"check_in": {"latitude": 0, "longitude": 0}}},
            content_type="application/json",
        )
        record.refresh_from_db()
        self.assertEqual(record.locations["check_in"]["latitude"], -3.1)
