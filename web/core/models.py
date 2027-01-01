from django.db import models
from django.utils.translation import gettext_lazy as _


class Language(models.Model):
    """Язык книги. Справочник, управляется из админки."""

    code = models.CharField(
        _("код"),
        max_length=8,
        unique=True,
        help_text=_("ISO 639-1 или 639-2: ru, en, de, zh."),
    )
    name = models.CharField(
        _("название"),
        max_length=100,
        help_text=_("Самоназвание: русский, English, Deutsch, 中文."),
    )
    sort_order = models.PositiveSmallIntegerField(_("порядок"), default=0)
    is_active = models.BooleanField(
        _("активен"),
        default=True,
        help_text=_("Неактивные языки не предлагаются при вводе, но остаются у книг."),
    )

    class Meta:
        verbose_name = _("язык")
        verbose_name_plural = _("языки")
        ordering = ("sort_order", "name")

    def __str__(self) -> str:
        return self.name