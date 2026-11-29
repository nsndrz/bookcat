from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView

from .forms import AuthorForm
from .models import Author


class AuthorListView(ListView):
    model = Author
    template_name = "catalog/author_list.html"
    context_object_name = "authors"


class AuthorCreateView(CreateView):
    model = Author
    form_class = AuthorForm
    template_name = "catalog/author_form.html"
    success_url = reverse_lazy("catalog:author_list")
