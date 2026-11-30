from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Author, AuthorName


class AuthorNameInline(admin.TabularInline):
    model = AuthorName
    extra = 1
    fields = ("language", "is_native", "last_name", "first_name", "middle_name")
    # sort_key вычисляется в AuthorName.save(), в форме его не показываем


@admin.register(Author)
class AuthorAdmin(admin.ModelAdmin):
    list_display = ("name", "is_pseudonym", "birth_year", "death_year")
    list_filter = ("is_pseudonym",)
    search_fields = ("names__last_name", "names__first_name", "names__middle_name")
    filter_horizontal = ("real_authors",)
    inlines = [AuthorNameInline]
    fieldsets = (
        (None, {"fields": ("is_pseudonym", "real_authors")}),
        (
            _("даты жизни"),
            {
                "fields": (
                    ("birth_year", "birth_month", "birth_day"),
                    ("death_year", "death_month", "death_day"),
                )
            },
        ),
    )

    def get_queryset(self, request):
        # Author.__str__ -> display_name() -> self.names.all(); без prefetch будет N+1
        return super().get_queryset(request).prefetch_related("names")

    @admin.display(description=_("ФИО"))
    def name(self, obj):
        return obj.display_name()