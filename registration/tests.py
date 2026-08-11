from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from django.contrib.auth.models import Group
from core.models import User
from registration.models import Enterprise, Employee

class EmployeeAPITestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.group = Group.objects.create(name="Managers", is_active=True)
        self.user = User.objects.create(
            name="Employee Original",
            username="emp_user",
            email="emp@example.com"
        )
        self.user.groups.add(self.group)
        self.enterprise = Enterprise.objects.create(name="Tech Corp")
        self.employee = Employee.objects.create(
            user=self.user,
            enterprise=self.enterprise,
            enrollment="REG-001",
            role="Dev",
            base_salary=3000.00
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
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.assertEqual(self.employee.enrollment, "REG-999")
        self.assertEqual(self.employee.role, "Senior Dev")

    def test_patch_nested_user_dict(self):
        response = self.client.patch(
            f"/api/registration/employee/{self.employee.id}/",
            {
                "enrollment": "REG-002",
                "user": {
                    "name": "Employee Updated Name",
                    "email": "updated@example.com"
                }
            },
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.employee.refresh_from_db()
        self.user.refresh_from_db()
        self.assertEqual(self.employee.enrollment, "REG-002")
        self.assertEqual(self.user.name, "Employee Updated Name")
        self.assertEqual(self.user.email, "updated@example.com")

    def test_patch_top_level_user_fields(self):
        response = self.client.patch(
            f"/api/registration/employee/{self.employee.id}/",
            {"name": "Top Level Updated Name"},
            format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "Top Level Updated Name")
