from django.views.generic import ListView

from .models import Author


class AuthorList(ListView):
    model = Author
    template_name = "authors/author_list.html"
    context_object_name = "authors"
    paginate_by = 50

    def get_queryset(self):
        # сортировка по языку пользователя (LocaleMiddleware уже в MIDDLEWARE);
        # prefetch_related обязателен: display_name() дергает self.names
        return Author.objects.ordered_by_name().prefetch_related("names")