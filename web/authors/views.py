from django.views.generic import DetailView, ListView

from .models import Author


class AuthorList(ListView):
    model = Author
    template_name = "authors/author_list.html"
    context_object_name = "authors"
    paginate_by = 50

    def get_queryset(self):
        return Author.objects.ordered_by_name().prefetch_related("names")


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