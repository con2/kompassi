from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [  # noqa: RUF012
        ("solmukohta2028", "0001_initial"),
    ]

    operations = [  # noqa: RUF012
        migrations.RemoveField(
            model_name="signupextra",
            name="email_alias",
        ),
    ]
