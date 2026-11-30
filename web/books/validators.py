from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


def normalize_isbn(value: str | None) -> str | None:
    if not value:
        return None
    cleaned = value.replace("-", "").replace(" ", "").strip().upper()
    return cleaned or None


def _isbn10_ok(value: str) -> bool:
    if len(value) != 10 or not value[:9].isdigit():
        return False
    last = value[9]
    if last not in "0123456789X":
        return False
    digits = [int(ch) for ch in value[:9]] + [10 if last == "X" else int(last)]
    return sum((10 - i) * d for i, d in enumerate(digits)) % 11 == 0


def _isbn13_ok(value: str) -> bool:
    if len(value) != 13 or not value.isdigit() or not value.startswith(("978", "979")):
        return False
    total = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(value[:12]))
    return (10 - total % 10) % 10 == int(value[12])


def validate_isbn_10(value: str) -> None:
    normalized = normalize_isbn(value)
    if normalized and not _isbn10_ok(normalized):
        raise ValidationError(_("Некорректный ISBN-10 (не сходится контрольная цифра)."))


def validate_isbn_13(value: str) -> None:
    normalized = normalize_isbn(value)
    if normalized and not _isbn13_ok(normalized):
        raise ValidationError(_("Некорректный ISBN-13 (не сходится контрольная цифра)."))


def isbn13_from_isbn10(isbn_10: str) -> str:
    body = "978" + isbn_10[:9]
    total = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(body))
    return body + str((10 - total % 10) % 10)