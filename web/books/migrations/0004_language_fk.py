import django.db.models.deletion
from django.db import migrations, models

PAIRS = (
    ("Edition", "language_code", "language"),
    ("Book", "original_language_code", "original_language"),
)


def codes_to_fk(apps, schema_editor):
    Language = apps.get_model("core", "Language")
    by_code = {lang.code: lang.pk for lang in Language.objects.all()}

    for model_name, old, new in PAIRS:
        model = apps.get_model("books", model_name)
        codes = (
            model.objects.exclude(**{f"{old}": ""})
            .exclude(**{f"{old}__isnull": True})
            .values_list(old, flat=True)
            .distinct()
        )
        for code in codes:
            pk = by_code.get(code)
            if pk is not None:
                model.objects.filter(**{old: code}).update(**{f"{new}_id": pk})


def fk_to_codes(apps, schema_editor):
    Language = apps.get_model("core", "Language")

    for model_name, old, new in PAIRS:
        model = apps.get_model("books", model_name)
        for lang in Language.objects.all():
            model.objects.filter(**{f"{new}_id": lang.pk}).update(**{old: lang.code})


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("books", "0003_shelf_edition_shelf"),
        ("core", "0002_seed_languages"),
    ]

    operations = [
        migrations.RenameField(
            model_name="edition", old_name="language", new_name="language_code"
        ),
        migrations.RenameField(
            model_name="book",
            old_name="original_language",
            new_name="original_language_code",
        ),
        migrations.AddField(
            model_name="edition",
            name="language",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="editions",
                to="core.language",
                verbose_name="язык издания",
            ),
        ),
        migrations.AddField(
            model_name="book",
            name="original_language",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="original_books",
                to="core.language",
                verbose_name="язык оригинала",
                help_text="Язык, на котором произведение написано.",
            ),
        ),
        migrations.RunPython(codes_to_fk, fk_to_codes),
        migrations.RemoveField(model_name="edition", name="language_code"),
        migrations.RemoveField(model_name="book", name="original_language_code"),
    ]