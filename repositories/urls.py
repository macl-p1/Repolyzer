from django.urls import path

from . import views

urlpatterns = [
    path("add/", views.RepositoryCreateView.as_view(), name="repository_add"),
]
