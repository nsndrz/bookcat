from django.db import models
from django.utils.translation import gettext_lazy as _

from core.languages import LANGUAGE_CHOICES


class Series(models.Model):
    """Авторский цикл. Название уникально: в цикл могут входить книги разных авторов."""

    title = models.CharField(_("название цикла"), max_length=255, unique=True)
    original_language = models.CharField(
        _("язык оригинала"), max_length=8, choices=LANGUAGE_CHOICES, blank=True
    )
    description = models.TextField(_("описание"), blank=True)

    class Meta:
        verbose_name = _("цикл")
        verbose_name_plural = _("циклы")
        ordering = ("title",)

    def __str__(self) -> str:
        return self.title