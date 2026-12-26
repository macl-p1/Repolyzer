from django.urls import path

from . import views

urlpatterns = [
    path("", views.RepositoryListView.as_view(), name="repository_list"),
    path("add/", views.RepositoryCreateView.as_view(), name="repository_add"),
    path("<int:pk>/", views.RepositoryDetailView.as_view(), name="repository_detail"),
]
