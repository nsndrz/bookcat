from django.contrib import admin

from .models import Series


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ("title", "original_language")
    list_filter = ("original_language",)
    search_fields = ("title",)