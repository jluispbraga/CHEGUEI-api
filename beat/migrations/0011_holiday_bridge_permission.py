from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('beat', '0010_holiday'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='holiday',
            options={
                'managed': True,
                'ordering': ['date'],
                'permissions': [('manage_bridge_day', 'Pode definir dias ponte e escolher os grupos que também podem')],
                'verbose_name': 'Feriado / dia ponte',
            },
        ),
    ]
