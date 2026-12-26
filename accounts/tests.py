from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AuthTests(TestCase):
    password = "s3cure-Pass-987"

    def test_sign_up_log_in_and_log_out(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "alice",
                "password1": self.password,
                "password2": self.password,
            },
        )
        self.assertRedirects(response, reverse("login"))

        response = self.client.post(
            reverse("login"), {"username": "alice", "password": self.password}
        )
        self.assertRedirects(response, reverse("repository_list"))

        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_wrong_password_does_not_log_in(self):
        User.objects.create_user("alice", password=self.password)
        response = self.client.post(
            reverse("login"), {"username": "alice", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
