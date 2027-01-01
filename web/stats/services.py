"""Сбор статистики библиотеки.

Точка расширения — PANEL_BUILDERS. Каждый элемент: функция без аргументов,
возвращающая Panel. Чтобы добавить блок, допишите функцию и строку в списке.
"""

from __future__ import annotations

import logging
from typing import Callable

from django.db.models import Count
from django.utils.translation import gettext as _

from books.models import Book, Edition, EditionContent

from .panels import Bar, Card, Column, Panel

logger = logging.getLogger(__name__)

# Сколько строк показывать поимённо; остальные сворачиваются в одну.
TOP_LANGUAGES = 8
TOP_PUBLISHERS = 8
TOP_CONTENT_TYPES = 8

# Годы ниже этого считаем опечаткой и в диаграмму не пускаем.
MIN_PLAUSIBLE_YEAR = 1000
# Желаемое число подписей на оси.
AXIS_LABELS = 12
# Ширина столбца диаграммы годов написания.
DECADE = 10

def _percent(value: int, total: int) -> int:
    return round(value * 100 / total) if total else 0


def _collapse(items: list[tuple[str, int]], limit: int, tail_label: str):
    """Оставляет первые limit-1 строк, хвост суммирует в одну подпись."""
    items = sorted(items, key=lambda item: (-item[1], str(item[0]).casefold()))
    if len(items) <= limit:
        return items
    head, tail = items[: limit - 1], items[limit - 1 :]
    return head + [(tail_label, sum(n for _, n in tail))]


def _language_labels() -> dict[str, str]:
    """Код языка -> человекочитаемая подпись из LANGUAGE_CHOICES."""
    field = Edition._meta.get_field("language")
    return {str(key): label for key, label in (field.choices or ())}


def totals_panel() -> Panel:
    books = Book.objects.count()
    editions = Edition.objects.count()
    read = Edition.objects.filter(is_read=True).count()
    return Panel(
        key="totals",
        title=_("Фонд"),
        kind="cards",
        cards=(
            Card(_("Всего книг"), books, _("произведений в каталоге")),
            Card(_("Изданий"), editions, _("физических экземпляров")),
            Card(
                _("Прочитано"),
                read,
                _("%(p)s%% изданий") % {"p": _percent(read, editions)},
            ),
        ),
    )


def languages_panel() -> Panel:
    rows = Edition.objects.values("language__name").annotate(n=Count("pk"))
    items = [
        (row["language__name"] or _("не указан"), row["n"]) for row in rows
    ]
    total = sum(n for _, n in items)
    items = _collapse(items, TOP_LANGUAGES, _("другие языки"))

    return Panel(
        key="languages",
        title=_("Языки изданий"),
        kind="bars",
        bars=[Bar(label=label, value=n, percent=_percent(n, total)) for label, n in items],
        empty=_("Пока нет ни одного издания."),
        note=_("Всего изданий: %(n)s") % {"n": total},
    )


def content_types_panel() -> Panel:
    labels = {value: str(label) for value, label in EditionContent.choices}
    rows = Edition.objects.values("content_type").annotate(n=Count("pk"))
    items = [
        (labels.get(row["content_type"]) or _("не указан"), row["n"])
        for row in rows
    ]
    total = sum(n for _, n in items)
    items = _collapse(items, TOP_CONTENT_TYPES, _("другие типы"))

    return Panel(
        key="content_types",
        title=_("Типы содержания"),
        kind="bars",
        bars=[Bar(label=label, value=n, percent=_percent(n, total)) for label, n in items],
        empty=_("Пока нет ни одного издания."),
        note=_("Всего изданий: %(n)s") % {"n": total},
    )


def publishers_panel() -> Panel:
    rows = Edition.objects.values("publisher__name").annotate(n=Count("pk"))
    items = [
        (row["publisher__name"] or _("издательство не указано"), row["n"]) for row in rows
    ]
    total = sum(n for _, n in items)
    items = _collapse(items, TOP_PUBLISHERS, _("остальные издательства"))

    return Panel(
        key="publishers",
        title=_("Издательства"),
        kind="bars",
        bars=[Bar(label=label, value=n, percent=_percent(n, total)) for label, n in items],
        empty=_("Пока нет ни одного издания."),
        note=_("Всего издательств: %(n)s")
        % {"n": Edition.objects.values("publisher").distinct().count()},
    )


def _nice_step(span: int, target: int = AXIS_LABELS) -> int:
    """Шаг подписей оси: из «круглых» чисел, чтобы меток было около target."""
    for step in (1, 2, 5, 10, 20, 25, 50, 100):
        if span / step <= target:
            return step
    return 100


def years_panel() -> Panel:
    base = Edition.objects.exclude(published_year__isnull=True)
    rows = (
        base.filter(published_year__gte=MIN_PLAUSIBLE_YEAR)
        .values("published_year")
        .annotate(n=Count("pk"))
    )
    counts = {row["published_year"]: row["n"] for row in rows}

    notes = []
    undated = Edition.objects.filter(published_year__isnull=True).count()
    if undated:
        notes.append(_("Год издания не указан: %(n)s") % {"n": undated})
    implausible = base.filter(published_year__lt=MIN_PLAUSIBLE_YEAR).count()
    if implausible:
        notes.append(_("Год вне диапазона: %(n)s") % {"n": implausible})

    if not counts:
        return Panel(
            key="years",
            title=_("Годы изданий"),
            kind="columns",
            empty=_("Ни у одного издания не указан год."),
            note=" ".join(notes),
        )

    lo, hi = min(counts), max(counts)
    peak = max(counts.values())
    step = _nice_step(hi - lo + 1)

    columns = []
    for year in range(lo, hi + 1):
        value = counts.get(year, 0)
        columns.append(
            Column(
                label=str(year) if year % step == 0 else "",
                value=value,
                percent=max(round(value * 100 / peak), 3) if value else 0,
                tooltip=_("%(y)s год: %(n)s") % {"y": year, "n": value},
            )
        )

    notes.append(_("Диапазон: %(lo)s–%(hi)s") % {"lo": lo, "hi": hi})
    return Panel(
        key="years",
        title=_("Годы изданий"),
        kind="columns",
        columns=columns,
        note=" ".join(notes),
    )


def written_years_panel() -> Panel:
    """Распределение книг по десятилетиям написания.

    Ось сплошная: пустые десятилетия остаются столбцами нулевой высоты,
    чтобы хронология не сжималась. В отличие от years_panel, где единица
    оси — год: издания лежат плотно, годы написания разрежены.
    """
    base = Book.objects.exclude(written_year__isnull=True)
    rows = (
        base.filter(written_year__gte=MIN_PLAUSIBLE_YEAR)
        .values("written_year")
        .annotate(n=Count("pk"))
    )

    buckets: dict[int, int] = {}
    for row in rows:
        decade = row["written_year"] // DECADE * DECADE
        buckets[decade] = buckets.get(decade, 0) + row["n"]

    notes = []
    undated = Book.objects.filter(written_year__isnull=True).count()
    if undated:
        notes.append(_("Год написания не указан: %(n)s") % {"n": undated})
    implausible = base.filter(written_year__lt=MIN_PLAUSIBLE_YEAR).count()
    if implausible:
        notes.append(_("Год вне диапазона: %(n)s") % {"n": implausible})

    if not buckets:
        return Panel(
            key="written_years",
            title=_("Годы написания"),
            kind="columns",
            empty=_("Ни у одной книги не указан год написания."),
            note=" ".join(notes),
        )

    first, last = min(buckets), max(buckets)
    starts = range(first, last + DECADE, DECADE)
    peak = max(buckets.values())
    label_step = _nice_step(len(starts))

    columns = []
    for index, start in enumerate(starts):
        value = buckets.get(start, 0)
        columns.append(
            Column(
                label=str(start) if index % label_step == 0 else "",
                value=value,
                percent=max(round(value * 100 / peak), 3) if value else 0,
                tooltip=_("%(lo)s–%(hi)s: %(n)s")
                % {"lo": start, "hi": start + DECADE - 1, "n": value},
            )
        )

    notes.append(
        _("Диапазон: %(lo)s–%(hi)s") % {"lo": first, "hi": last + DECADE - 1}
    )
    return Panel(
        key="written_years",
        title=_("Годы написания"),
        kind="columns",
        columns=columns,
        note=" ".join(notes),
    )


PANEL_BUILDERS: list[Callable[[], Panel]] = [
    totals_panel,
    languages_panel,
    content_types_panel,
    publishers_panel,
    years_panel,
    written_years_panel,
]


def build_panels() -> list[Panel]:
    """Собирает панели; сломанный построитель не роняет страницу."""
    panels: list[Panel] = []
    for builder in PANEL_BUILDERS:
        try:
            panels.append(builder())
        except Exception:
            logger.exception("Построитель панели %r упал", builder.__name__)
    return panels