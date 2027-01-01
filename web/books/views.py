from django.db.models import F, Q, Value
from django.db.models.functions import Coalesce, NullIf
from django.views.generic import DetailView, ListView

from .models import Book, Edition


class EditionList(ListView):
    model = Edition
    template_name = "books/edition_list.html"
    context_object_name = "editions"
    paginate_by = 50

    def group_by_shelf(self):
        return self.request.GET.get("group") == "shelf"

    def get_queryset(self):
        qs = (
            Edition.objects.select_related("book", "publisher", "publisher_series", "shelf", "language")
            .prefetch_related("book__contributors__author__names")
            .annotate(
                sort_title=Coalesce(NullIf("title", Value("")), F("book__title"))
            )
        )
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(sort_title__icontains=q) | Q(book__title__icontains=q)
            )
        if self.group_by_shelf():
            # {% regroup %} не сортирует вход: полки обязаны идти подряд,
            # поэтому полка становится первым ключом, а прежний порядок — после неё
            return qs.order_by(
                F("shelf__name").asc(nulls_last=True),
                "sort_title",
                "published_year",
            )
        return qs.order_by("sort_title", "published_year")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["q"] = self.request.GET.get("q", "").strip()
        context["group_by_shelf"] = self.group_by_shelf()
        return context


class EditionDetail(DetailView):
    model = Edition
    template_name = "books/edition_detail.html"
    context_object_name = "edition"

    def get_queryset(self):
        return (Edition.objects.select_related("book", "publisher", "publisher_series", "shelf", "language")
        .prefetch_related(
            "book__contributors__author__names",
            "book__editions__publisher",
            "contributors__author__names",
        ))


class BookDetail(DetailView):
    model = Book
    template_name = "books/book_detail.html"
    context_object_name = "book"

    def get_queryset(self):
        return (Book.objects.select_related("series", "original_language")
        .prefetch_related(
            "contributors__author__names",
            "editions__publisher",
            "editions__publisher_series",
            "editions__shelf",
        ))