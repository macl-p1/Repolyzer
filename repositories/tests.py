from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Repository


class AddRepositoryTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice")
        self.url = reverse("repository_add")

    def add(self, github_url):
        return self.client.post(self.url, {"name": "demo", "github_url": github_url})

    def test_anonymous_user_is_sent_to_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('login')}?next={self.url}")

    def test_url_is_normalised_and_owner_is_the_logged_in_user(self):
        self.client.force_login(self.alice)
        self.add("https://github.com/django/django.git/")
        repository = Repository.objects.get()
        self.assertEqual(repository.owner, self.alice)
        self.assertEqual(repository.github_url, "https://github.com/django/django")

    def test_bad_urls_are_rejected(self):
        self.client.force_login(self.alice)
        for bad in [
            "https://gitlab.com/a/b",
            "https://github.com/django",
            "https://github.com.evil.com/a/b",
            "https://github.com/a/b/tree/main",
        ]:
            with self.subTest(bad):
                response = self.add(bad)
                self.assertTrue(response.context["form"].errors)
        self.assertEqual(Repository.objects.count(), 0)

    def test_same_user_cannot_add_a_repository_twice(self):
        self.client.force_login(self.alice)
        self.add("https://github.com/django/django")
        self.add("https://github.com/Django/Django")
        self.assertEqual(Repository.objects.count(), 1)

    def test_two_users_can_add_the_same_repository(self):
        for user in [self.alice, User.objects.create_user("bob")]:
            self.client.force_login(user)
            self.add("https://github.com/django/django")
        self.assertEqual(Repository.objects.count(), 2)
