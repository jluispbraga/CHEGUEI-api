import os
from unittest import mock

from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db import connection
from django.test import TestCase

from core.filters import GroupFilters
from core.models import User
from core.serializers import GroupSerializer


class GroupModelTestCase(TestCase):
    def test_group_has_is_active_column_and_default(self):
        group = Group.objects.create(name="Test Group")
        self.assertTrue(hasattr(group, "is_active"))
        self.assertTrue(group.is_active)

        # Check DB table name
        self.assertEqual(Group._meta.db_table, "auth_group")

        # Verify DB column in auth_group
        with connection.cursor() as cursor:
            cursor.execute("SELECT is_active FROM auth_group WHERE id = %s", [group.id])
            row = cursor.fetchone()
            self.assertIsNotNone(row)
            self.assertTrue(row[0])

    def test_group_serializer_includes_is_active(self):
        group = Group.objects.create(name="Active Group", is_active=True)
        serializer = GroupSerializer(group)
        self.assertIn("is_active", serializer.data)
        self.assertTrue(serializer.data["is_active"])

    def test_group_filter_by_is_active(self):
        g1 = Group.objects.create(name="Active Group", is_active=True)
        g2 = Group.objects.create(name="Inactive Group", is_active=False)

        qs = Group.objects.all()
        f_active = GroupFilters({"is_active": "true"}, queryset=qs)
        self.assertIn(g1, f_active.qs)
        self.assertNotIn(g2, f_active.qs)

        f_inactive = GroupFilters({"is_active": "false"}, queryset=qs)
        self.assertIn(g2, f_inactive.qs)
        self.assertNotIn(g1, f_inactive.qs)


class UserTestCase(TestCase):
    def test_user_creation(self):
        user = User.objects.create_user(username="testuser", password="password123")
        self.assertEqual(user.username, "testuser")
        self.assertTrue(user.check_password("password123"))

    def test_user_api_create_with_password(self):
        admin = User.objects.create_user(username="admin_creator", password="password123", is_staff=True)
        self.client.force_login(admin)
        response = self.client.post(
            "/api/core/user/",
            data={
                "username": "api_created_user",
                "name": "API User",
                "email": "apiuser@test.com",
                "password": "apipassword123",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.json())
        created = User.objects.get(username="api_created_user")
        self.assertTrue(created.check_password("apipassword123"))

    def test_updated_at_updates_on_save(self):
        user = User.objects.create_user(username="testuser_update", password="password123")
        initial_updated_at = user.updated_at
        user.first_name = "Updated Name"
        user.save()
        user.refresh_from_db()
        self.assertGreaterEqual(user.updated_at, initial_updated_at)


class DefaultPermissionPolicyTestCase(TestCase):
    PROTECTED_LIST_ENDPOINTS = (
        "/api/core/user/",
        "/api/core/group/",
        "/api/core/user_group/",
        "/api/core/permission/",
        "/api/registration/enterprise/",
        "/api/registration/employee/",
        "/api/registration/beat/",
        "/api/registration/employee_beat/",
        "/api/beat/journey/",
        "/api/beat/journey_record/",
        "/api/beat/payroll/list_runs/",
    )

    def test_anonymous_requests_are_rejected_on_every_viewset(self):
        for endpoint in self.PROTECTED_LIST_ENDPOINTS:
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.get(endpoint).status_code, 401)

    def test_anonymous_cannot_create_superuser(self):
        response = self.client.post(
            "/api/core/user/",
            data={
                "name": "Intruso",
                "username": "intruso",
                "email": "x@x.com",
                "password": "abc",
                "is_superuser": True,
                "is_staff": True,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        self.assertFalse(User.objects.filter(username="intruso").exists())

    def test_login_endpoints_remain_public(self):
        User.objects.create_user(username="login_user", password="password123", name="Login User")
        response = self.client.post(
            "/api/core/user/login/",
            data={"username": "login_user", "password": "password123"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            "/api/registration/employee/login/",
            data={"username": "login_user", "password": "wrong"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)
        self.assertIn("error", response.json())


class PrivilegedUserFieldsTestCase(TestCase):
    def _create_user_as(self, actor, username):
        self.client.force_login(actor)
        return self.client.post(
            "/api/core/user/",
            data={
                "name": username,
                "username": username,
                "email": f"{username}@test.com",
                "password": "password123",
                "is_superuser": True,
                "is_staff": True,
            },
            content_type="application/json",
        )

    def test_non_admin_cannot_grant_privileges(self):
        actor = User.objects.create_user(username="common_user", password="password123")
        response = self._create_user_as(actor, "escalated")
        self.assertEqual(response.status_code, 201)
        created = User.objects.get(username="escalated")
        self.assertFalse(created.is_superuser)
        self.assertFalse(created.is_staff)

    def test_admin_can_grant_privileges(self):
        actor = User.objects.create_user(username="staff_user", password="password123", is_staff=True)
        response = self._create_user_as(actor, "promoted")
        self.assertEqual(response.status_code, 201)
        created = User.objects.get(username="promoted")
        self.assertTrue(created.is_superuser)
        self.assertTrue(created.is_staff)


class RootUrlTestCase(TestCase):
    def test_root_redirects_to_api_core(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/api/core/")
