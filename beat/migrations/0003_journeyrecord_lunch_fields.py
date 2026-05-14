from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('beat', '0002_alter_journeyrecord_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='journeyrecord',
            name='lunch_start',
            field=models.TimeField(blank=True, null=True, verbose_name='Saída para Almoço'),
        ),
        migrations.AddField(
            model_name='journeyrecord',
            name='lunch_end',
            field=models.TimeField(blank=True, null=True, verbose_name='Retorno do Almoço'),
        ),
    ]
