from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('beat', '0011_holiday_bridge_permission'),
    ]

    operations = [
        migrations.AddField(
            model_name='journeyrecord',
            name='locations',
            field=models.JSONField(blank=True, default=dict, verbose_name='Locais das marcações'),
        ),
    ]
