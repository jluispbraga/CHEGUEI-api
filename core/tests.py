from django.contrib.auth.models import Group, Permission
from django.db import connection
from django.test import TestCase
from rest_framework.authtoken.models import Token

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


class LogoutTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="logout_user", password="password123")

    def test_logout_ends_session(self):
        self.client.force_login(self.user)
        response = self.client.post("/api/core/user/logout/")
        self.assertEqual(response.status_code, 204)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_revokes_token(self):
        token = Token.objects.create(user=self.user)
        response = self.client.post("/api/core/user/logout/", HTTP_AUTHORIZATION=f"Token {token.key}")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Token.objects.filter(user=self.user).exists())


class RootUrlTestCase(TestCase):
    def test_root_redirects_to_api_core(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/api/core/")


class PermissionAssociateGroupTestCase(TestCase):
    def setUp(self):
        self.permission = Permission.objects.first()
        self.group = Group.objects.create(name="Gestores", is_active=True)
        self.payload = {"permission_id": self.permission.id, "group_id": self.group.id}

    def test_non_admin_cannot_associate_or_disassociate_permissions(self):
        self.client.force_login(User.objects.create_user(username="comum", password="x", email="comum@example.test"))
        self.assertEqual(self.client.post("/api/core/permission/associate_group/", self.payload).status_code, 403)
        self.assertEqual(self.client.post("/api/core/permission/disassociate_group/", self.payload).status_code, 403)
        self.assertFalse(self.group.permissions.exists())

    def test_admin_associates_and_disassociates_permissions(self):
        self.client.force_login(
            User.objects.create_user(username="adm", password="x", email="adm@example.test", is_staff=True)
        )
        self.assertEqual(self.client.post("/api/core/permission/associate_group/", self.payload).status_code, 200)
        self.assertTrue(self.group.permissions.filter(id=self.permission.id).exists())
        self.assertEqual(self.client.post("/api/core/permission/disassociate_group/", self.payload).status_code, 200)
        self.assertFalse(self.group.permissions.exists())
