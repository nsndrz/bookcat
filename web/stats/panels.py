"""Структуры панелей статистики.

Панель — независимый блок страницы. Видов два:
  cards — набор крупных чисел;
  bars  — распределение с горизонтальными полосами.
Новый вид добавляется здесь и в шаблоне stats/overview.html.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class Card:
    label: str
    value: int
    hint: str = ""


@dataclass(frozen=True)
class Bar:
    label: str
    value: int
    percent: int  # доля от общего числа, целые проценты


@dataclass(frozen=True)
class Column:
    label: str      # пусто — подпись не выводится
    value: int
    percent: int    # высота, % от самого высокого столбца
    tooltip: str = ""


@dataclass(frozen=True)
class Panel:
    key: str
    title: str
    kind: str = "cards"  # "cards" | "bars" | "columns"
    cards: Sequence[Card] = ()
    bars: Sequence[Bar] = ()
    columns: Sequence[Column] = ()
    empty: str = ""
    note: str = ""