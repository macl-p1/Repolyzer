import re
from urllib.parse import urlparse

from django import forms

from .models import Repository

GITHUB_PATH = re.compile(r"([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+)")


class RepositoryForm(forms.ModelForm):
    class Meta:
        model = Repository
        # `owner` is set by the view, so a user cannot choose it.
        fields = ["github_url", "name", "description"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_github_url(self):
        parsed = urlparse(self.cleaned_data["github_url"])
        if parsed.hostname != "github.com":
            raise forms.ValidationError("Enter a github.com URL.")

        path = parsed.path.strip("/").removesuffix(".git")
        match = GITHUB_PATH.fullmatch(path)
        if not match:
            raise forms.ValidationError(
                "The URL must look like https://github.com/owner/name."
            )

        # Rebuild from the checked parts so each repo has one stored form.
        url = f"https://github.com/{match[1]}/{match[2]}"

        # `owner` is not a form field, so the model constraint is not checked here.
        if Repository.objects.filter(owner=self.user, github_url__iexact=url).exists():
            raise forms.ValidationError("You have already added this repository.")
        return url


class RepositoryEditForm(forms.ModelForm):
    class Meta:
        model = Repository
        # The URL can't change: the analysis would no longer match it.
        fields = ["name", "description"]
