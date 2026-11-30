from django.conf import settings
from django.utils.translation import gettext_lazy as _

# Коды, которых нет в settings.LANGUAGES, но они нужны каталогу.
EXTRA_LANGUAGES = [
    ("la", _("латынь")),
    ("grc", _("древнегреческий")),
    ("cu", _("церковнославянский")),
    ("eo", _("эсперанто")),
]


def language_choices() -> list[tuple[str, str]]:
    """Единый список языков сайта: ISO 639-1 из settings + дополнения."""
    base = list(settings.LANGUAGES)
    known = {code for code, _name in base}
    return base + [item for item in EXTRA_LANGUAGES if item[0] not in known]


# Вычисляется при импорте моделей; используется во всех приложениях.
LANGUAGE_CHOICES = language_choices()