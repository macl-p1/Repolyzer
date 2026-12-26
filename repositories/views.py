from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import RepositoryEditForm, RepositoryForm


class OwnedRepositoryMixin(LoginRequiredMixin):
    """Limit a view to the logged-in user's repositories; others give a 404."""

    def get_queryset(self):
        return self.request.user.repositories.all()


class RepositoryListView(OwnedRepositoryMixin, ListView):
    pass


class RepositoryDetailView(OwnedRepositoryMixin, DetailView):
    pass


class RepositoryCreateView(LoginRequiredMixin, CreateView):
    form_class = RepositoryForm
    template_name = "repositories/repository_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        # The owner comes from the session, never from POST data.
        form.instance.owner = self.request.user
        return super().form_valid(form)


class RepositoryUpdateView(OwnedRepositoryMixin, UpdateView):
    form_class = RepositoryEditForm


class RepositoryDeleteView(OwnedRepositoryMixin, DeleteView):
    success_url = reverse_lazy("repository_list")
