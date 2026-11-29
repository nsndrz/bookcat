from django.db import models
from django.utils.translation import gettext_lazy as _


class Author(models.Model):
    """Автор: ФИО. Пока без связей с книгами."""

    last_name = models.CharField(_("фамилия"), max_length=100)
    first_name = models.CharField(_("имя"), max_length=100, blank=True)
    middle_name = models.CharField(_("отчество"), max_length=100, blank=True)

    class Meta:
        verbose_name = _("автор")
        verbose_name_plural = _("авторы")
        ordering = ["last_name", "first_name", "middle_name"]

    def __str__(self):
        return " ".join(p for p in (self.last_name, self.first_name, self.middle_name) if p)
