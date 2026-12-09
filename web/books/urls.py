from django.urls import path

from . import views

app_name = "books"

urlpatterns = [
    path("", views.EditionList.as_view(), name="edition_list"),
    path("origin/<int:pk>/", views.BookDetail.as_view(), name="book_detail"),
    path("<int:pk>/", views.EditionDetail.as_view(), name="edition_detail"),
]