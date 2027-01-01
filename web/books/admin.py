from django.contrib import admin
from django.db.models import Count
from django.utils.translation import gettext_lazy as _

from .models import (
    Book,
    BookContributor,
    Edition,
    EditionContributor,
    Publisher,
    PublisherSeries,
    Shelf,
)


@admin.register(Shelf)
class ShelfAdmin(admin.ModelAdmin):
    list_display = ("name", "note", "n_editions")
    search_fields = ("name",)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(n=Count("editions"))

    @admin.display(description=_("изданий"), ordering="n")
    def n_editions(self, obj):
        return obj.n


class BookContributorInline(admin.TabularInline):
    model = BookContributor
    extra = 1
    autocomplete_fields = ("author",)
    ordering = ("role", "position")


class EditionContributorInline(admin.TabularInline):
    model = EditionContributor
    extra = 1
    autocomplete_fields = ("author",)
    ordering = ("role", "position")


class EditionInline(admin.StackedInline):
    model = Edition
    extra = 0
    autocomplete_fields = ("publisher", "publisher_series")
    fieldsets = (
        (None, {"fields": ("publisher", "published_year", "publisher_series")}),
        (_("Заголовок издания"), {"fields": ("title", "subtitle")}),
        (_("Идентификаторы"), {"fields": ("isbn_10", "isbn_13")}),
        (_("Описание"), {"fields": ("cover_type", "content_type", "language", "pages")}),
        (_("Приобретение"), {"fields": ("purchased_at", "price", "currency")}),
        (_("Чтение"), {"fields": ("is_read", "read_at")}),
        (_("Прочее"), {"fields": ("notes",)}),
    )


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "written_year", "series", "series_volume", "editions_count")
    list_filter = ("original_language", "series")
    search_fields = ("title", "subtitle", "contributors__author__name", "editions__isbn_13")
    autocomplete_fields = ("series",)
    inlines = (BookContributorInline, EditionInline)
    fieldsets = (
        (None, {"fields": ("title", "subtitle", "original_language")}),
        (_("Цикл"), {"fields": ("series", "series_volume")}),
        (_("Дата"), {"fields": ("written_year",)}),
    )

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .select_related("series")
            .prefetch_related("contributors__author", "editions")
        )

    @admin.display(description=_("изданий"))
    def editions_count(self, obj: Book) -> int:
        return len(obj.editions.all())


@admin.register(Edition)
class EditionAdmin(admin.ModelAdmin):
    list_display = ("__str__", "book", "publisher", "published_year", "is_read", "shelf")
    list_editable = ("shelf",)
    list_select_related = ("book", "publisher", "shelf")
    list_filter = ("is_read", "language", "content_type", "cover_type", "shelf")
    search_fields = ("title", "book__title", "isbn_10", "isbn_13", "publisher__name")
    autocomplete_fields = ("book", "publisher", "publisher_series")
    inlines = (EditionContributorInline,)


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(PublisherSeries)
class PublisherSeriesAdmin(admin.ModelAdmin):
    list_display = ("title", "publisher")
    search_fields = ("title",)
    autocomplete_fields = ("publisher",)


admin.site.register(BookContributor)
admin.site.register(EditionContributor)