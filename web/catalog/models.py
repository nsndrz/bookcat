from django.db import models
from django.utils.translation import gettext_lazy as _


class Book(models.Model):
    ...
    author = models.ForeignKey(
        "authors.Author",
        on_delete=models.PROTECT,      # как было у тебя — поставь своё
        related_name="catalog_books",
        verbose_name=_("автор"),
    )