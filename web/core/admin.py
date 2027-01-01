from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Language


@admin.register(Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "sort_order", "is_active")
    list_editable = ("sort_order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("code", "name")
    ordering = ("sort_order", "name")

    fieldsets = (
        (None, {"fields": ("code", "name")}),
        (_("Показ"), {"fields": ("sort_order", "is_active")}),
    )