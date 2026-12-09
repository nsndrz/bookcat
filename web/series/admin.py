from django.utils.translation import gettext_lazy as _
from django.db.models import Count
from django.contrib import admin

from .models import Series


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ("title", "total_books", "owned")
    search_fields = ("title",)
    fields = ("title", "total_books")

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_owned=Count("books"))

    @admin.display(description=_("в каталоге"), ordering="_owned")
    def owned(self, obj) -> int:
        return obj._owned