from django.conf import settings
from django.db import models
from django.urls import reverse


class Repository(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="repositories",
    )

    name = models.CharField(max_length=200)
    github_url = models.URLField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        # One user cannot add the same URL twice; different users can.
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "github_url"],
                name="unique_repository_per_owner",
            )
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("repository_detail", kwargs={"pk": self.pk})
