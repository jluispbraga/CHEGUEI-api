"""Popula o banco com dados de demonstração (idempotente). Uso: python manage.py seed_demo"""

import datetime
import os

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from beat.models import Journey, JourneyRecord
from core.models import User
from registration.models import Employee, Enterprise

DEMO_ENTERPRISE = "Empresa Demonstração"
EMPLOYEES = (("maria", "Maria Souza", "Analista"), ("joao", "João Lima", "Assistente"))


class Command(BaseCommand):
    help = "Cria administrador, empresa, funcionários, jornadas e batidas de exemplo."

    def handle(self, *args, **options):
        admin_password = os.environ.get("DEMO_ADMIN_PASSWORD")
        employee_password = os.environ.get("DEMO_EMPLOYEE_PASSWORD")
        if not admin_password or not employee_password:
            raise CommandError("Defina DEMO_ADMIN_PASSWORD e DEMO_EMPLOYEE_PASSWORD.")

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"name": "Administrador", "email": "admin@cheguei.local", "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password(admin_password)
            admin.save()

        enterprise, _ = Enterprise.objects.get_or_create(name=DEMO_ENTERPRISE, defaults={"legal_name": DEMO_ENTERPRISE})
        today = timezone.localdate()
        for username, name, role in EMPLOYEES:
            user, user_created = User.objects.get_or_create(
                username=username, defaults={"name": name, "email": f"{username}@cheguei.local"}
            )
            if user_created:
                user.set_password(employee_password)
                user.save()
            employee, _ = Employee.objects.get_or_create(user=user, enterprise=enterprise, defaults={"role": role})
            Journey.objects.get_or_create(
                employee=employee,
                defaults={"scale": "5x2", "start_time": datetime.time(8, 0), "end_time": datetime.time(17, 0)},
            )
            for back in range(1, 11):
                day = today - datetime.timedelta(days=back)
                if day.weekday() >= 5:
                    continue
                JourneyRecord.objects.get_or_create(
                    employee=employee,
                    date=day,
                    defaults={
                        "check_in": datetime.time(8, 0),
                        "lunch_start": datetime.time(12, 0),
                        "lunch_end": datetime.time(13, 0),
                        "check_out": datetime.time(17, 0),
                    },
                )
        self.stdout.write(self.style.SUCCESS("Dados de demonstração prontos."))
