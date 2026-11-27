from django.test import TestCase

from core.models import User


class GroupedPermissionsTestCase(TestCase):
    def test_admin_gets_matrix_and_others_are_denied(self):
        admin = User.objects.create_user(username="adm", name="Adm", email="adm@t.com", password="x", is_staff=True)
        common = User.objects.create_user(username="c", name="C", email="c@t.com", password="x")
        self.client.force_login(common)
        self.assertEqual(self.client.get("/api/core/permission/grouped/").status_code, 403)
        self.client.force_login(admin)
        data = self.client.get("/api/core/permission/grouped/").json()
        area = next(a for a in data if a["area"] == "beat.journeyrecord")
        self.assertEqual(set(area["permissions"]), {"view", "add", "change", "delete"})
