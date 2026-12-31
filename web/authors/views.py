import unicodedata
from itertools import groupby

from django.views.generic import DetailView, ListView

from .models import Author


def _initial(author: Author) -> str:
    """Первая буква фамилии для указателя: из ключа сортировки.

    Ключ уже casefold-нут и очищен от диакритики, поэтому порядок блоков
    совпадает с порядком авторов в queryset. Пустой ключ (нет написаний ФИО)
    и не-буквы уходят в блок «#».
    """
    key = (getattr(author, "_sort_key", "") or "").strip()
    if not key:
        return "#"
    first = key[0]
    return first.upper() if unicodedata.category(first).startswith("L") else "#"


class AuthorList(ListView):
    model = Author
    template_name = "authors/author_list.html"
    context_object_name = "authors"

    def get_queryset(self):
        return Author.objects.ordered_by_name().prefetch_related("names")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        authors = list(context["authors"])
        context["total"] = len(authors)
        # groupby требует, чтобы одинаковые ключи шли подряд — это обеспечено
        # сортировкой по _sort_key в ordered_by_name().
        context["groups"] = [
            (letter, list(items)) for letter, items in groupby(authors, key=_initial)
        ]
        return context


class AuthorDetail(DetailView):
    model = Author
    template_name = "authors/author_detail.html"
    context_object_name = "author"

    def get_queryset(self):
        return Author.objects.prefetch_related(
            "names",
            "real_authors__names",
            "pseudonyms__names",
            "book_contributions__book",
        )