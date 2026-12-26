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


class ViewRepositoryTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice")
        self.bob = User.objects.create_user("bob")
        self.alices = Repository.objects.create(
            owner=self.alice, name="alices-repo", github_url="https://github.com/a/a"
        )
        Repository.objects.create(
            owner=self.bob, name="bobs-repo", github_url="https://github.com/b/b"
        )

    def test_dashboard_lists_only_your_own_repositories(self):
        self.client.force_login(self.alice)
        response = self.client.get(reverse("repository_list"))
        self.assertContains(response, "alices-repo")
        self.assertNotContains(response, "bobs-repo")

    def test_owner_can_view_the_detail_page(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.alices.get_absolute_url())
        self.assertContains(response, "alices-repo")

    def test_another_user_gets_404(self):
        self.client.force_login(self.bob)
        response = self.client.get(self.alices.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_anonymous_user_is_sent_to_login(self):
        for url in [reverse("repository_list"), self.alices.get_absolute_url()]:
            with self.subTest(url):
                response = self.client.get(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}")


class ChangeRepositoryTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice")
        self.bob = User.objects.create_user("bob")
        self.repository = Repository.objects.create(
            owner=self.alice, name="old", github_url="https://github.com/a/a"
        )
        self.edit_url = reverse("repository_edit", args=[self.repository.pk])
        self.delete_url = reverse("repository_delete", args=[self.repository.pk])

    def test_owner_can_edit_name_but_not_url(self):
        self.client.force_login(self.alice)
        response = self.client.post(
            self.edit_url, {"name": "new", "github_url": "https://github.com/x/y"}
        )
        self.assertRedirects(response, self.repository.get_absolute_url())
        self.repository.refresh_from_db()
        self.assertEqual(self.repository.name, "new")
        self.assertEqual(self.repository.github_url, "https://github.com/a/a")

    def test_owner_can_delete(self):
        self.client.force_login(self.alice)
        self.assertContains(self.client.get(self.delete_url), "Delete old?")
        self.assertEqual(Repository.objects.count(), 1)  # GET only asks
        response = self.client.post(self.delete_url)
        self.assertRedirects(response, reverse("repository_list"))
        self.assertEqual(Repository.objects.count(), 0)

    def test_another_user_cannot_edit_or_delete(self):
        self.client.force_login(self.bob)
        for url in [self.edit_url, self.delete_url]:
            with self.subTest(url):
                self.assertEqual(self.client.get(url).status_code, 404)
                response = self.client.post(url, {"name": "hacked"})
                self.assertEqual(response.status_code, 404)
        self.assertEqual(Repository.objects.get().name, "old")

    def test_anonymous_user_is_sent_to_login(self):
        for url in [self.edit_url, self.delete_url]:
            with self.subTest(url):
                response = self.client.post(url)
                self.assertRedirects(response, f"{reverse('login')}?next={url}")
        self.assertEqual(Repository.objects.count(), 1)
