from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.languages import LANGUAGE_CHOICES


class Series(models.Model):
    """Авторский цикл. Название уникально: в цикл могут входить книги разных авторов."""

    title = models.CharField(_("название цикла"), max_length=255, unique=True)
    total_books = models.PositiveSmallIntegerField(
        _("книг в цикле"),
        null=True,
        blank=True,
        help_text=_("Всего книг в цикле по данным автора/издателя. Пусто — неизвестно."),
    )
    description = models.TextField(_("описание"), blank=True)

    class Meta:
        verbose_name = _("цикл")
        verbose_name_plural = _("циклы")
        ordering = ("title",)

    def __str__(self) -> str:
        return self.title

    @property
    def owned_books(self) -> int:
        """Сколько книг цикла заведено в каталоге."""
        return self.books.count()

    def clean(self):
        super().clean()
        if self.total_books is not None and self.pk:
            owned = self.books.count()
            if self.total_books < owned:
                raise ValidationError(
                    {"total_books": _(
                        "В цикле не может быть меньше книг (%(total)d), "
                        "чем заведено в каталоге (%(owned)d)."
                    ) % {"total": self.total_books, "owned": owned}}
                )