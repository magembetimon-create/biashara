from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('management', '0196_interprisepermissions_view_staff_set_staff_role'),
    ]

    operations = [
        migrations.AddField(
            model_name='paymentakaunts',
            name='untraced',
            field=models.BooleanField(default=False),
        ),
    ]
