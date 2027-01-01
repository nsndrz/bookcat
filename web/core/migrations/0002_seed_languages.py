from django.db import migrations

SEED = [
    ("ru", "русский", 10),
    ("en", "English", 20),
    ("de", "Deutsch", 30),
    ("zh", "中文", 40),
]


def seed(apps, schema_editor):
    Language = apps.get_model("core", "Language")
    for code, name, order in SEED:
        Language.objects.update_or_create(
            code=code, defaults={"name": name, "sort_order": order}
        )


def unseed(apps, schema_editor):
    Language = apps.get_model("core", "Language")
    Language.objects.filter(code__in=[code for code, _, _ in SEED]).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]