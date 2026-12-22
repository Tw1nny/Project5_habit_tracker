from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

User = get_user_model()


class UserAPITests(APITestCase):
    def registration_data(self, **overrides):
        data = {
            "username": "new_user",
            "email": "user@example.com",
            "telegram_chat_id": "123456",
            "password": "StrongPass123!",
            "password_confirm": "StrongPass123!",
        }
        data.update(overrides)
        return data

    def test_registration(self):
        response = self.client.post(
            reverse("register"), self.registration_data(), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("password", response.data)
        user = User.objects.get(username="new_user")
        self.assertTrue(user.check_password("StrongPass123!"))
        self.assertEqual(user.telegram_chat_id, "123456")

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("register"),
            self.registration_data(password_confirm="AnotherPass123!"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password_confirm", response.data)

    def test_registration_rejects_weak_password(self):
        response = self.client.post(
            reverse("register"),
            self.registration_data(password="12345678", password_confirm="12345678"),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_jwt_obtain_and_refresh(self):
        User.objects.create_user(username="jwt_user", password="StrongPass123!")
        response = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "jwt_user", "password": "StrongPass123!"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

        response = self.client.post(
            reverse("token_refresh"),
            {"refresh": response.data["refresh"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_profile_is_private_and_can_update_telegram_chat_id(self):
        user = User.objects.create_user(username="owner", password="StrongPass123!")
        profile_url = reverse("profile")
        self.assertEqual(
            self.client.get(profile_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(profile_url).status_code, status.HTTP_200_OK)
        response = self.client.patch(
            profile_url, {"telegram_chat_id": "987654"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user.refresh_from_db()
        self.assertEqual(user.telegram_chat_id, "987654")
