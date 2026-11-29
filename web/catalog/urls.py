from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.AuthorListView.as_view(), name="author_list"),
    path("authors/new/", views.AuthorCreateView.as_view(), name="author_create"),
]
