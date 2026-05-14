"""
Management command para consolidar registros de jornada duplicados.

Problema: versões anteriores do register_beat criavam um novo JourneyRecord
a cada ciclo entrada/saída, resultando em múltiplos registros por dia.

Este comando percorre todos os dias com mais de 1 registro por funcionário,
ordena por created_at e tenta consolidar em um único registro com:
  - check_in    ← primeiro registro
  - lunch_start ← check_out do primeiro registro (se houver segundo)
  - lunch_end   ← check_in do segundo registro (se houver)
  - check_out   ← check_out do último registro

Registros extras são deletados após a consolidação.

Uso:
  python manage.py consolidate_journey_records
  python manage.py consolidate_journey_records --dry-run   # apenas exibe, não altera
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from beat.models import JourneyRecord


class Command(BaseCommand):
    help = 'Consolida registros de jornada duplicados (múltiplos por dia) em um único registro.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Apenas exibe o que seria feito, sem alterar o banco.',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        mode = '[DRY-RUN] ' if dry_run else ''

        self.stdout.write(f'{mode}Iniciando consolidação de registros duplicados...\n')

        # Busca pares (employee, date) com mais de 1 registro
        from django.db.models import Count
        duplicates = (
            JourneyRecord.objects
            .values('employee_id', 'date')
            .annotate(total=Count('id'))
            .filter(total__gt=1)
            .order_by('date', 'employee_id')
        )

        if not duplicates.exists():
            self.stdout.write(self.style.SUCCESS('Nenhum registro duplicado encontrado.'))
            return

        total_groups = duplicates.count()
        self.stdout.write(f'{mode}Encontrados {total_groups} grupos duplicados.\n')

        consolidated = 0
        errors = 0

        for dup in duplicates:
            emp_id = dup['employee_id']
            day = dup['date']
            records = list(
                JourneyRecord.objects
                .filter(employee_id=emp_id, date=day)
                .order_by('created_at')
            )

            if len(records) < 2:
                continue

            first = records[0]
            last = records[-1]

            # Monta os campos consolidados
            new_check_in    = first.check_in
            new_lunch_start = None
            new_lunch_end   = None
            new_check_out   = None

            if len(records) == 2:
                # Apenas entrada e saída — sem almoço
                new_check_out = last.check_out or last.check_in

            elif len(records) == 3:
                # Entrada + saída almoço + retorno (sem check_out final)
                new_lunch_start = records[0].check_out or records[1].check_in
                new_lunch_end   = records[1].check_in or records[2].check_in
                new_check_out   = records[2].check_out

            elif len(records) >= 4:
                # Ciclo completo: entrada / almoço-ida / almoço-volta / saída
                new_lunch_start = records[0].check_out or records[1].check_in
                new_lunch_end   = records[1].check_out or records[2].check_in
                new_check_out   = last.check_out

            self.stdout.write(
                f'{mode}Consolidando employee_id={emp_id} date={day} '
                f'({len(records)} registros) → '
                f'in={new_check_in} ls={new_lunch_start} le={new_lunch_end} out={new_check_out}'
            )

            if not dry_run:
                try:
                    with transaction.atomic():
                        first.check_in    = new_check_in
                        first.lunch_start = new_lunch_start
                        first.lunch_end   = new_lunch_end
                        first.check_out   = new_check_out
                        first.save(update_fields=['check_in', 'lunch_start', 'lunch_end', 'check_out', 'updated_at'])

                        # Remove registros extras
                        ids_to_delete = [r.id for r in records[1:]]
                        JourneyRecord.objects.filter(id__in=ids_to_delete).delete()
                        consolidated += 1
                except Exception as exc:
                    self.stderr.write(f'  ERRO ao consolidar employee_id={emp_id} date={day}: {exc}')
                    errors += 1
            else:
                consolidated += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'\n{mode}Concluído. Grupos consolidados: {consolidated}. Erros: {errors}.'
            )
        )
