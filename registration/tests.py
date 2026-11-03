from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from core.models import User
from registration.models import Employee, Enterprise
from registration.validators import is_valid_cnpj


class EmployeeAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(User.objects.create_user(username="api_admin", is_staff=True))
        self.group = Group.objects.create(name="Managers", is_active=True)
        self.user = User.objects.create(name="Employee Original", username="emp_user", email="emp@example.com")
        self.user.groups.add(self.group)
        self.enterprise = Enterprise.objects.create(name="Tech Corp")
        self.employee = Employee.objects.create(
            user=self.user, enterprise=self.enterprise, enrollment="REG-001", role="Dev", base_salary=3000.00
        )

    def test_list_employees(self):
        response = self.client.get("/api/registration/employee/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)

    def test_patch_employee_fields(self):
        response = self.client.patch(
            f"/api/registration/employee/{self.employee.id}/",
            {"enrollment": "REG-999", "role": "Senior Dev"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.enrollment, "REG-999")
        self.assertEqual(self.employee.role, "Senior Dev")

    def test_patch_nested_user_dict(self):
        response = self.client.patch(
            f"/api/registration/employee/{self.employee.id}/",
            {"enrollment": "REG-002", "user": {"name": "Employee Updated Name", "email": "updated@example.com"}},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.user.refresh_from_db()
        self.assertEqual(self.employee.enrollment, "REG-002")
        self.assertEqual(self.user.name, "Employee Updated Name")
        self.assertEqual(self.user.email, "updated@example.com")

    def test_patch_top_level_user_fields(self):
        response = self.client.patch(
            f"/api/registration/employee/{self.employee.id}/", {"name": "Top Level Updated Name"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "Top Level Updated Name")


class EmployeeLoginTestCase(TestCase):
    def test_login_returns_user_name_and_enterprise_without_biometrics(self):
        user = User.objects.create_user(
            username="app_user", password="password123", name="Ana App", email="ana@example.test"
        )
        enterprise = Enterprise.objects.create(name="Empresa App")
        Employee.objects.create(user=user, enterprise=enterprise)

        response = self.client.post(
            "/api/registration/employee/login/",
            data={"username": "app_user", "password": "password123"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["user"], {"id": user.id, "username": "app_user", "name": "Ana App"})
        self.assertEqual(data["enterprise"], {"id": enterprise.id, "name": "Empresa App"})
        self.assertIn("token", data)


class CnpjValidatorTestCase(TestCase):
    def test_valid_cnpj(self):
        self.assertTrue(is_valid_cnpj("11222333000181"))

    def test_invalid_cnpj(self):
        for value in ("abc123", "11222333000180", "11111111111111", "1122233300018"):
            with self.subTest(value=value):
                self.assertFalse(is_valid_cnpj(value))


class EnterpriseCnpjAPITestCase(TestCase):
    URL = "/api/registration/enterprise/"

    def setUp(self):
        self.client = APIClient()
        self.client.force_authenticate(User.objects.create_user(username="cnpj_admin", is_staff=True))

    def test_rejects_invalid_cnpj(self):
        response = self.client.post(self.URL, {"name": "Empresa Teste", "cnpj": "abc123"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("cnpj", response.data)
        self.assertFalse(Enterprise.objects.exists())

    def test_stores_only_digits(self):
        response = self.client.post(self.URL, {"name": "Empresa Teste", "cnpj": "11.222.333/0001-81"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Enterprise.objects.get().cnpj, "11222333000181")

    def test_rejects_duplicate_cnpj(self):
        Enterprise.objects.create(name="Existente", cnpj="11222333000181")
        response = self.client.post(self.URL, {"name": "Duplicada", "cnpj": "11.222.333/0001-81"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Enterprise.objects.count(), 1)

    def test_update_keeps_own_cnpj(self):
        enterprise = Enterprise.objects.create(name="Existente", cnpj="11222333000181")
        response = self.client.patch(
            f"{self.URL}{enterprise.id}/", {"name": "Renomeada", "cnpj": "11222333000181"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_blank_cnpj_is_stored_as_null(self):
        response = self.client.post(self.URL, {"name": "Sem CNPJ", "cnpj": ""}, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(Enterprise.objects.get().cnpj)
