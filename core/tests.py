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


class DefaultCredentialsTestCase(TestCase):
    def test_migrate_does_not_create_default_admin(self):
        self.assertFalse(User.objects.filter(username="admin").exists())

    def test_createsuperuser_reads_password_from_environment(self):
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": "S3nha-Forte-Bootstrap"}):
            call_command("createsuperuser", interactive=False, username="root", email="root@test.com", verbosity=0)
        root = User.objects.get(username="root")
        self.assertTrue(root.is_superuser)
        self.assertTrue(root.is_staff)
        self.assertTrue(root.check_password("S3nha-Forte-Bootstrap"))

    def test_api_rejects_weak_password(self):
        self.client.force_login(User.objects.create_user(username="staff", password="S3nha-Forte-Staff", is_staff=True))
        response = self.client.post(
            "/api/core/user/",
            data={"name": "Fraca", "username": "fraca", "email": "fraca@test.com", "password": "123456"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.json())
        self.assertFalse(User.objects.filter(username="fraca").exists())


class RootUrlTestCase(TestCase):
    def test_root_redirects_to_api_core(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/api/core/")
