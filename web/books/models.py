from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.urls import reverse

from .validators import (
    isbn13_from_isbn10,
    normalize_isbn,
    validate_isbn_10,
    validate_isbn_13,
)

YEAR_VALIDATORS = [MinValueValidator(1), MaxValueValidator(2100)]


class Shelf(models.Model):
    name = models.CharField(_("полка"), max_length=50, unique=True)
    note = models.TextField(_("примечание"), blank=True)

    class Meta:
        verbose_name = _("полка")
        verbose_name_plural = _("полки")
        ordering = ["name"]

    def __str__(self):
        return self.name


class BookContributorRole(models.TextChoices):
    AUTHOR = "author", _("автор")


class EditionContributorRole(models.TextChoices):
    TRANSLATOR = "translator", _("переводчик")
    EDITOR = "editor", _("редактор")
    ILLUSTRATOR = "illustrator", _("иллюстратор")
    COMPILER = "compiler", _("составитель")


class CoverType(models.TextChoices):
    HARD = "hard", _("твёрдая")
    SOFT = "soft", _("мягкая")
    HARD_SUP = "hard_sup", _("твёрдая с суперобложкой")
    SOFT_SUP = "soft_sup", _("мягкая с суперобложкой")
    INTEGRAL = "integral", _("интегральная")
    LEATHER = "leather", _("кожаная")
    OTHER = "other", _("другая")


class EditionContent(models.TextChoices):
    NOVEL = "novel", _("роман")
    NOVELLA = "novella", _("повесть")
    COLLECTION = "collection", _("сборник")
    SHORT_STORIES = "short_stories", _("сборник рассказов")
    MEMOIRS = "memoirs", _("мемуары")
    MONOGRAPH = "monograph", _("монография")
    TEXTBOOK = "textbook", _("учебник")
    REFERENCE = "reference", _("справочник")
    COLLECTED_WORKS = "collected_works", _("собрание сочинений")
    COLLECTED_LECTURES = "collected_lectures", _("собрание лекций")
    NON_FICTION = "non_fiction", _("документальное")


class Book(models.Model):
    """Произведение — существует независимо от конкретного издания."""

    title = models.CharField(
        _("заголовок"),
        max_length=500,
        db_index=True,
        help_text=_("Заголовок на языке оригинала."),
    )

    original_language = models.ForeignKey(
        "core.Language",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="original_books",
        verbose_name=_("язык оригинала"),
        help_text=_("Язык, на котором произведение написано."),
    )
    subtitle = models.CharField(_("подзаголовок"), max_length=500, blank=True)

    authors = models.ManyToManyField(
        "authors.Author",
        through="BookContributor",
        related_name="books",
        blank=True,
        verbose_name=_("авторы и участники"),
    )

    written_year = models.PositiveSmallIntegerField(
        _("год написания / первого издания"),
        null=True,
        blank=True,
        validators=YEAR_VALIDATORS,
    )

    series = models.ForeignKey(
        "series.Series",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="books",
        verbose_name=_("цикл"),
    )
    series_volume = models.CharField(
        _("том в цикле"),
        max_length=20,
        blank=True,
        help_text=_("Строкой: «1», «2а», «IV», «0.5»."),
    )

    created_at = models.DateTimeField(_("создано"), auto_now_add=True)
    updated_at = models.DateTimeField(_("изменено"), auto_now=True)

    class Meta:
        verbose_name = _("книга")
        verbose_name_plural = _("книги")
        ordering = ("title",)
        indexes = [models.Index(fields=("series", "series_volume"))]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self):
        return reverse("books:book_detail", args=[self.pk])

    def author_names(self):
        """Авторы произведения одной строкой, для списков."""
        return [c.author for c in self.contributors.all() if c.role == BookContributorRole.AUTHOR]


class BookContributor(models.Model):
    """Роль участника на уровне произведения."""

    book = models.ForeignKey(
        Book, on_delete=models.CASCADE, related_name="contributors", verbose_name=_("книга")
    )
    author = models.ForeignKey(
        "authors.Author",
        on_delete=models.PROTECT,
        related_name="book_contributions",
        verbose_name=_("участник"),
    )
    role = models.CharField(
        _("роль"), max_length=16, choices=BookContributorRole, default=BookContributorRole.AUTHOR
    )
    position = models.PositiveSmallIntegerField(_("порядок"), default=0)

    class Meta:
        verbose_name = _("участник книги")
        verbose_name_plural = _("участники книги")
        ordering = ("role", "position", "pk")
        constraints = [
            models.UniqueConstraint(
                fields=("book", "author", "role"), name="bookcontributor_unique_book_author_role"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.author} — {self.get_role_display()}"


class PublisherSeries(models.Model):
    """Издательская серия (не путать с авторским циклом)."""

    publisher = models.ForeignKey(
        "books.Publisher",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="series",
        verbose_name=_("издательство"),
    )
    title = models.CharField(_("название серии"), max_length=255)

    class Meta:
        verbose_name = _("издательская серия")
        verbose_name_plural = _("издательские серии")
        ordering = ("title",)
        constraints = [
            models.UniqueConstraint(
                fields=("publisher", "title"), name="publisherseries_unique_publisher_title"
            ),
        ]

    def __str__(self) -> str:
        return self.title


class Edition(models.Model):
    """Конкретное издание и одновременно физический экземпляр."""

    book = models.ForeignKey(
        Book, on_delete=models.CASCADE, related_name="editions", verbose_name=_("книга")
    )

    title = models.CharField(
        _("заголовок издания"),
        max_length=500,
        blank=True,
        default="",
        help_text=_(
            "Заголовок на языке издания. Пусто — совпадает с заголовком книги."
        ),
    )

    subtitle = models.CharField(
        _("подзаголовок издания"), max_length=500, blank=True, default=""
    )

    publisher = models.ForeignKey(
        "books.Publisher",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="editions",
        verbose_name=_("издательство"),
    )

    published_year = models.PositiveSmallIntegerField(
        _("год издания"), null=True, blank=True, validators=YEAR_VALIDATORS
    )

    isbn_10 = models.CharField(
        _("ISBN-10"),
        max_length=10,
        null=True,
        blank=True,
        unique=True,
        validators=[validate_isbn_10],
        help_text=_("Цифры и X в конце; дефисы можно вводить, они отбрасываются."),
    )
    isbn_13 = models.CharField(
        _("ISBN-13"),
        max_length=13,
        null=True,
        blank=True,
        unique=True,
        validators=[validate_isbn_13],
    )

    publisher_series = models.ForeignKey(
        PublisherSeries,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="editions",
        verbose_name=_("издательская серия"),
    )

    cover_type = models.CharField(
        _("тип обложки"), max_length=16, choices=CoverType, blank=True
    )

    content_type = models.CharField(
        _("тип содержания"),
        max_length=20,
        choices=EditionContent,
        blank=True,
        default="",
    )
    
    language = models.ForeignKey(
        "core.Language",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="editions",
        verbose_name=_("язык издания"),
    )
    pages = models.PositiveIntegerField(
        _("число страниц"), null=True, blank=True, validators=[MinValueValidator(1)]
    )

    purchased_at = models.DateField(_("дата приобретения"), null=True, blank=True)

    price = models.DecimalField(
        _("цена приобретения"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))],
    )
    currency = models.CharField(_("валюта"), max_length=3, default="RUB")

    is_read = models.BooleanField(_("прочитано"), default=False)
    read_at = models.DateField(_("дата прочтения"), null=True, blank=True)

    notes = models.TextField(_("примечания"), blank=True)
    created_at = models.DateTimeField(_("создано"), auto_now_add=True)
    updated_at = models.DateTimeField(_("изменено"), auto_now=True)

    shelf = models.ForeignKey(
        Shelf,
        verbose_name=_("полка"),
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="editions",
    )

    class Meta:
        verbose_name = _("издание")
        verbose_name_plural = _("издания")
        ordering = ("book", "published_year")
        indexes = [
            models.Index(fields=("book", "published_year")),
            models.Index(fields=("is_read",)),
        ]

    @property
    def display_title(self) -> str:
        """Заголовок для показа: собственный, иначе заголовок произведения."""
        return self.title or self.book.title

    def __str__(self) -> str:
        parts = [self.display_title]
        if self.published_year:
            parts.append(str(self.published_year))
        if self.publisher_id:
            parts.append(str(self.publisher))
        return ", ".join(parts)

    def get_absolute_url(self):
        return reverse("books:edition_detail", args=[self.pk])

    def clean(self):
        super().clean()
        self.isbn_10 = normalize_isbn(self.isbn_10)
        self.isbn_13 = normalize_isbn(self.isbn_13)

        if self.isbn_10 and not self.isbn_13:
            self.isbn_13 = isbn13_from_isbn10(self.isbn_10)
        elif self.isbn_10 and self.isbn_13:
            expected = isbn13_from_isbn10(self.isbn_10)
            if self.isbn_13 != expected:
                raise ValidationError(
                    {"isbn_13": _("ISBN-13 не соответствует ISBN-10 (%(expected)s).")
                     % {"expected": expected}}
                )
        if self.read_at and not self.is_read:
            self.is_read = True


class EditionContributor(models.Model):
    """Роль участника на уровне конкретного издания (переводчик и т. п.)."""

    edition = models.ForeignKey(
        Edition, on_delete=models.CASCADE, related_name="contributors", verbose_name=_("издание")
    )
    author = models.ForeignKey(
        "authors.Author",
        on_delete=models.PROTECT,
        related_name="edition_contributions",
        verbose_name=_("участник"),
    )
    role = models.CharField(
        _("роль"),
        max_length=16,
        choices=EditionContributorRole,
        default=EditionContributorRole.TRANSLATOR,
    )
    position = models.PositiveSmallIntegerField(_("порядок"), default=0)

    class Meta:
        verbose_name = _("участник издания")
        verbose_name_plural = _("участники издания")
        ordering = ("role", "position", "pk")
        constraints = [
            models.UniqueConstraint(
                fields=("edition", "author", "role"),
                name="editioncontributor_unique_edition_author_role",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.author} — {self.get_role_display()}"

class Publisher(models.Model):
    name = models.CharField(_("название"), max_length=500, db_index=True)

    class Meta:
        verbose_name = _("издательство")
        verbose_name_plural = _("издательства")
        ordering = ("name",)

    def __str__(self) -> str:
        return f"{self.name}"
