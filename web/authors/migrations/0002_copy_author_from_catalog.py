import unicodedata

from django.db import migrations

# Язык, на который переносится единственное существовавшее написание.
SOURCE_LANGUAGE = "ru"


def build_sort_key(*parts):
    """Копия authors.models.build_sort_key: миграция не должна зависеть от текущего кода."""
    text = " ".join(p for p in parts if p).casefold()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.split())[:300]


def _reset_pk_sequence(schema_editor, table):
    """После вставки явных pk счётчик последовательности надо сдвинуть."""
    connection = schema_editor.connection
    if connection.vendor != "postgresql":
        return
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT setval(pg_get_serial_sequence(%s, 'id'), "
            "COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM "
            + connection.ops.quote_name(table),
            [table],
        )


def copy_authors(apps, schema_editor):
    OldAuthor = apps.get_model("catalog", "Author")
    Author = apps.get_model("authors", "Author")
    AuthorName = apps.get_model("authors", "AuthorName")
    db = schema_editor.connection.alias

    names = []
    for old in OldAuthor.objects.using(db).order_by("pk").iterator():
        Author.objects.using(db).create(pk=old.pk)
        names.append(
            AuthorName(
                author_id=old.pk,
                language=SOURCE_LANGUAGE,
                is_native=True,
                last_name=old.last_name,
                first_name=old.first_name,
                middle_name=old.middle_name,
                sort_key=build_sort_key(
                    old.last_name, old.first_name, old.middle_name
                ),
            )
        )
    AuthorName.objects.using(db).bulk_create(names, batch_size=500)
    _reset_pk_sequence(schema_editor, "authors_author")


def copy_authors_backwards(apps, schema_editor):
    OldAuthor = apps.get_model("catalog", "Author")
    Author = apps.get_model("authors", "Author")
    AuthorName = apps.get_model("authors", "AuthorName")
    db = schema_editor.connection.alias

    for author in Author.objects.using(db).order_by("pk").iterator():
        names = AuthorName.objects.using(db).filter(author_id=author.pk)
        name = names.filter(is_native=True).first() or names.order_by("pk").first()
        if name is None:
            continue
        OldAuthor.objects.using(db).update_or_create(
            pk=author.pk,
            defaults={
                "last_name": name.last_name,
                "first_name": name.first_name,
                "middle_name": name.middle_name,
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("authors", "0001_initial"),
        ("catalog", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(copy_authors, copy_authors_backwards),
    ]