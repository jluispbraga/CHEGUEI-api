from rest_framework import permissions


class EnterpriseWritePermission(permissions.BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_staff or request.user.is_superuser:
            return True

        if request.method in ["POST", "PUT", "PATCH", "DELETE"]:
            employee = request.user.employee_set.first()
            if not employee or not employee.enterprise:
                return False

        return True

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_staff or request.user.is_superuser:
            return True

        employee = request.user.employee_set.first()
        if not employee or not employee.enterprise:
            return False

        target_enterprise = getattr(obj, "enterprise", obj if hasattr(obj, "employees") else None)
        return target_enterprise == employee.enterprise
