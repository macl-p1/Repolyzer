from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import RepositoryForm


class RepositoryCreateView(LoginRequiredMixin, CreateView):
    form_class = RepositoryForm
    template_name = "repositories/repository_form.html"
    success_url = reverse_lazy("home")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        # The owner comes from the session, never from POST data.
        form.instance.owner = self.request.user
        return super().form_valid(form)
