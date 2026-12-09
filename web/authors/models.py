import datetime
import unicodedata

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.db.models import OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.utils.translation import get_language, gettext_lazy as _
from django.urls import reverse

# Язык написания: любой код BCP-47, не только из settings.LANGUAGES.
validate_language = RegexValidator(
    regex=r"^[a-z]{2,3}(-[a-z0-9]{2,8})*$",
    message=_("Код языка в формате BCP-47, например: ru, en, zh-hans, de-ch."),
)


def normalize_lang(code: str | None) -> str:
    """Канонический вид кода языка в проекте: нижний регистр, дефисы."""
    return (code or "").replace("_", "-").strip().lower()


def build_sort_key(*parts: str) -> str:
    """Ключ сортировки, не зависящий от коллации БД (одинаков на SQLite и PostgreSQL)."""
    text = " ".join(p for p in parts if p).casefold()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return " ".join(text.split())[:300]


def _partial_date(year: int | None, month: int | None, day: int | None) -> datetime.date | None:
    """Дата из неполной записи; None, если года нет или дата невозможна."""
    if year is None:
        return None
    try:
        return datetime.date(year, month or 1, day or 1)
    except ValueError:
        return None


class AuthorNameQuerySet(models.QuerySet):
    def for_language(self, lang: str):
        lang = normalize_lang(lang)
        return self.filter(language__in=(lang, lang.split("-")[0]))

    def native(self):
        return self.filter(is_native=True)


class AuthorName(models.Model):
    """Одно написание ФИО автора на одном языке. Одна метка языка — одно написание."""

    author = models.ForeignKey(
        "authors.Author",
        on_delete=models.CASCADE,
        related_name="names",
        verbose_name=_("автор"),
    )
    language = models.CharField(
        _("язык"),
        max_length=16,
        db_index=True,
        validators=[validate_language],
        help_text=_("Код языка по BCP-47: ru, en, zh-hans."),
    )
    is_native = models.BooleanField(
        _("родное написание"),
        default=False,
        help_text=_("Показывается, если для языка пользователя написания нет."),
    )
    last_name = models.CharField(_("фамилия"), max_length=100)
    first_name = models.CharField(_("имя"), max_length=100, blank=True, default="")
    middle_name = models.CharField(_("отчество"), max_length=100, blank=True, default="")

    # вычисляется в save(); нужен, чтобы порядок не зависел от ICU/libc в БД
    sort_key = models.CharField(
        _("ключ сортировки"), max_length=300, blank=True, default="", db_index=True
    )

    objects = AuthorNameQuerySet.as_manager()

    class Meta:
        verbose_name = _("написание ФИО")
        verbose_name_plural = _("написания ФИО")
        ordering = ["sort_key", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["author", "language"],
                name="uniq_author_name_language",
                violation_error_message=_("Для этого языка у автора уже есть написание."),
            ),
            models.UniqueConstraint(
                fields=["author"],
                condition=Q(is_native=True),
                name="uniq_native_author_name",
                violation_error_message=_("Родное написание может быть только одно."),
            ),
            models.CheckConstraint(
                condition=~Q(last_name=""),
                name="author_name_last_name_not_empty",
                violation_error_message=_("Фамилия не может быть пустой."),
            ),
        ]
        indexes = [
            models.Index(fields=["author", "language"], name="idx_name_author_lang"),
        ]

    def __str__(self):
        return self.full_name

    @property
    def full_name(self) -> str:
        return " ".join(
            p for p in (self.last_name, self.first_name, self.middle_name) if p
        )

    def save(self, *args, **kwargs):
        self.language = normalize_lang(self.language)
        self.sort_key = build_sort_key(self.last_name, self.first_name, self.middle_name)
        super().save(*args, **kwargs)


class AuthorQuerySet(models.QuerySet):
    def with_sort_key(self, lang: str | None = None):
        """Аннотирует _sort_key: язык пользователя -> родное написание -> любое другое."""
        lang = normalize_lang(lang or get_language())
        base = lang.split("-")[0]
        names = AuthorName.objects.filter(author=OuterRef("pk"))

        def pick(condition, order=("pk",)):
            return Subquery(
                names.filter(condition).order_by(*order).values("sort_key")[:1],
                output_field=models.CharField(),
            )

        key = Coalesce(
            pick(Q(language=lang)),
            pick(Q(language=base)),
            pick(Q(is_native=True)),
            pick(Q(), order=("language", "pk")),
            output_field=models.CharField(),
        )
        return self.annotate(_sort_key=key)

    def ordered_by_name(self, lang: str | None = None):
        return self.with_sort_key(lang).order_by("_sort_key", "pk")


class Author(models.Model):
    """Автор: написания ФИО по языкам, псевдоним, даты жизни."""

    is_pseudonym = models.BooleanField(
        _("псевдоним"),
        default=False,
        help_text=_("Если включено, ниже указываются авторы, скрывающиеся под этим именем."),
    )
    real_authors = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="pseudonyms",
        verbose_name=_("реальные авторы"),
    )

    birth_year = models.PositiveSmallIntegerField(
        _("год рождения"), null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(2100)],
    )
    birth_month = models.PositiveSmallIntegerField(
        _("месяц рождения"), null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(12)],
    )
    birth_day = models.PositiveSmallIntegerField(
        _("день рождения"), null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)],
    )
    death_year = models.PositiveSmallIntegerField(
        _("год смерти"), null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(2100)],
    )
    death_month = models.PositiveSmallIntegerField(
        _("месяц смерти"), null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(12)],
    )
    death_day = models.PositiveSmallIntegerField(
        _("день смерти"), null=True, blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)],
    )

    objects = AuthorQuerySet.as_manager()

    class Meta:
        verbose_name = _("автор")
        verbose_name_plural = _("авторы")
        # ФИО зависит от языка, поэтому Meta.ordering по нему невозможен:
        # используйте Author.objects.ordered_by_name()
        ordering = ["pk"]
        constraints = [
            models.CheckConstraint(
                condition=Q(birth_month__isnull=True) | Q(birth_year__isnull=False),
                name="author_birth_month_needs_year",
                violation_error_message=_("Месяц рождения указан без года."),
            ),
            models.CheckConstraint(
                condition=Q(birth_day__isnull=True) | Q(birth_month__isnull=False),
                name="author_birth_day_needs_month",
                violation_error_message=_("День рождения указан без месяца."),
            ),
            models.CheckConstraint(
                condition=Q(death_month__isnull=True) | Q(death_year__isnull=False),
                name="author_death_month_needs_year",
                violation_error_message=_("Месяц смерти указан без года."),
            ),
            models.CheckConstraint(
                condition=Q(death_day__isnull=True) | Q(death_month__isnull=False),
                name="author_death_day_needs_month",
                violation_error_message=_("День смерти указан без месяца."),
            ),
            models.CheckConstraint(
                condition=(
                    Q(death_year__isnull=True)
                    | Q(birth_year__isnull=True)
                    | Q(death_year__gte=models.F("birth_year"))
                ),
                name="author_death_not_before_birth",
                violation_error_message=_("Год смерти раньше года рождения."),
            ),
        ]

    def __str__(self):
        return self.display_name()

    # --- отображение ФИО ---

    def display_name(self, lang: str | None = None) -> str:
        """1) язык пользователя, 2) родное написание, 3) любое другое."""
        names = list(self.names.all())  # при prefetch_related("names") — без запросов
        if not names:
            return _("автор #%(pk)s") % {"pk": self.pk} if self.pk else _("новый автор")

        lang = normalize_lang(lang or get_language())
        base = lang.split("-")[0]

        for predicate in (
            lambda n: n.language == lang,
            lambda n: n.language == base,
            lambda n: n.is_native,
        ):
            for name in names:
                if predicate(name):
                    return name.full_name

        return min(names, key=lambda n: (n.language, n.pk)).full_name

    # --- даты ---

    @property
    def birth_date(self) -> datetime.date | None:
        return _partial_date(self.birth_year, self.birth_month, self.birth_day)

    @property
    def death_date(self) -> datetime.date | None:
        return _partial_date(self.death_year, self.death_month, self.death_day)

    @property
    def birth_precision(self) -> str | None:
        """'year' | 'month' | 'day' | None — для форматирования неполной даты."""
        if self.birth_year is None:
            return None
        return "day" if self.birth_day else "month" if self.birth_month else "year"

    # --- валидация того, что не выражается в БД ---

    def clean(self):
        super().clean()
        errors = {}

        if self.birth_date and self.death_date and self.death_date < self.birth_date:
            errors["death_year"] = _("Дата смерти раньше даты рождения.")

        if self.pk:
            if self.real_authors.filter(pk=self.pk).exists():
                errors["real_authors"] = _("Автор не может быть псевдонимом самого себя.")
            elif not self.is_pseudonym and self.real_authors.exists():
                errors["is_pseudonym"] = _(
                    "Указаны реальные авторы, но флаг «псевдоним» не стоит."
                )
            elif self._has_cycle():
                errors["real_authors"] = _("Циклическая ссылка между псевдонимами.")

        if errors:
            raise ValidationError(errors)

    def _has_cycle(self) -> bool:
        """Псевдоним -> реальные авторы -> их реальные авторы ... не должен вернуться в себя."""
        through = Author.real_authors.through
        seen = set()
        stack = list(
            through.objects.filter(from_author_id=self.pk).values_list(
                "to_author_id", flat=True
            )
        )
        while stack:
            pk = stack.pop()
            if pk == self.pk:
                return True
            if pk in seen:
                continue
            seen.add(pk)
            stack.extend(
                through.objects.filter(from_author_id=pk).values_list(
                    "to_author_id", flat=True
                )
            )
        return False

    def get_absolute_url(self):
        return reverse("authors:author_detail", args=[self.pk])