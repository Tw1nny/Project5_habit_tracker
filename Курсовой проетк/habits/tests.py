from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Habit

User = get_user_model()


def habit_data(**overrides):
    data = {
        "place": "Дома",
        "time": "08:00:00",
        "action": "Выпить стакан воды",
        "is_pleasant": False,
        "periodicity": 1,
        "reward": "Чашка кофе",
        "duration": 60,
        "is_public": False,
    }
    data.update(overrides)
    return data


class HabitModelTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="Pass12345!")

    def create_habit(self, **overrides):
        return Habit.objects.create(user=self.user, **habit_data(**overrides))

    def test_string_representation(self):
        habit = self.create_habit()
        self.assertIn("Выпить стакан воды", str(habit))
        self.assertIn("08:00", str(habit))

    def test_model_rejects_reward_with_related_habit(self):
        pleasant = self.create_habit(
            action="Принять ванну", is_pleasant=True, reward=None
        )
        habit = self.create_habit(reward=None, related_habit=pleasant)
        habit.reward = "Десерт"
        with self.assertRaises(ValidationError) as error:
            habit.full_clean()
        self.assertIn("reward", error.exception.message_dict)

    def test_model_rejects_non_pleasant_related_habit(self):
        useful = self.create_habit()
        habit = self.create_habit(reward=None)
        habit.related_habit = useful
        with self.assertRaises(ValidationError) as error:
            habit.full_clean()
        self.assertIn("related_habit", error.exception.message_dict)

    def test_model_rejects_reward_for_pleasant_habit(self):
        habit = self.create_habit(is_pleasant=True, reward=None)
        habit.reward = "Лишняя награда"
        with self.assertRaises(ValidationError) as error:
            habit.full_clean()
        self.assertIn("is_pleasant", error.exception.message_dict)


class HabitAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="Pass12345!")
        self.other_user = User.objects.create_user(
            username="other", password="Pass12345!"
        )
        self.client.force_authenticate(self.user)
        self.list_url = reverse("habit-list")

    def create_habit(self, user=None, **overrides):
        return Habit.objects.create(user=user or self.user, **habit_data(**overrides))

    def test_create_habit_assigns_current_user(self):
        response = self.client.post(self.list_url, habit_data(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"], self.user.id)
        self.assertEqual(Habit.objects.get().user, self.user)

    def test_list_contains_only_current_users_habits(self):
        self.create_habit(action="Моя привычка")
        self.create_habit(user=self.other_user, action="Чужая привычка")
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["action"], "Моя привычка")

    def test_owner_can_retrieve_update_and_delete_habit(self):
        habit = self.create_habit()
        detail_url = reverse("habit-detail", args=(habit.id,))

        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.patch(detail_url, {"action": "Новое действие"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["action"], "Новое действие")

        payload = habit_data(action="Полностью обновлённая привычка")
        response = self.client.put(detail_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.delete(detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Habit.objects.filter(id=habit.id).exists())

    def test_user_cannot_access_another_users_habit(self):
        habit = self.create_habit(user=self.other_user)
        detail_url = reverse("habit-detail", args=(habit.id,))
        for method in ("get", "patch", "put", "delete"):
            response = getattr(self.client, method)(detail_url)
            self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_public_list_contains_only_public_habits(self):
        self.create_habit(action="Публичная", is_public=True)
        self.create_habit(action="Приватная", is_public=False)
        self.create_habit(
            user=self.other_user,
            action="Чужая публичная",
            is_public=True,
        )
        response = self.client.get(reverse("public-habits"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        actions = {item["action"] for item in response.data["results"]}
        self.assertEqual(actions, {"Публичная", "Чужая публичная"})
        self.assertEqual(
            self.client.post(reverse("public-habits"), {}).status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_unauthenticated_user_cannot_use_habit_endpoints(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.get(self.list_url).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(reverse("public-habits")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_limit_offset_pagination(self):
        for index in range(7):
            self.create_habit(action=f"Привычка {index}")

        response = self.client.get(self.list_url)
        self.assertEqual(response.data["count"], 7)
        self.assertEqual(len(response.data["results"]), 5)
        self.assertIsNotNone(response.data["next"])

        response = self.client.get(self.list_url, {"limit": 5, "offset": 5})
        self.assertEqual(response.data["count"], 7)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNone(response.data["next"])

    def test_rejects_reward_and_related_habit_together(self):
        pleasant = self.create_habit(is_pleasant=True, reward=None)
        response = self.client.post(
            self.list_url,
            habit_data(related_habit=pleasant.id),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reward", response.data)

    def test_rejects_non_pleasant_related_habit(self):
        useful = self.create_habit()
        response = self.client.post(
            self.list_url,
            habit_data(reward=None, related_habit=useful.id),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("related_habit", response.data)

    def test_rejects_pleasant_habit_with_reward_or_related_habit(self):
        pleasant = self.create_habit(is_pleasant=True, reward=None)
        response = self.client.post(
            self.list_url,
            habit_data(is_pleasant=True),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            self.list_url,
            habit_data(
                is_pleasant=True,
                reward=None,
                related_habit=pleasant.id,
            ),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_accepts_pleasant_habit_as_reward(self):
        pleasant = self.create_habit(is_pleasant=True, reward=None)
        response = self.client.post(
            self.list_url,
            habit_data(reward=None, related_habit=pleasant.id),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_rejects_duration_over_120_seconds(self):
        response = self.client.post(
            self.list_url, habit_data(duration=121), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("duration", response.data)

    def test_rejects_invalid_periodicity(self):
        for periodicity in (0, 8):
            response = self.client.post(
                self.list_url,
                habit_data(periodicity=periodicity),
                format="json",
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn("periodicity", response.data)

    def test_partial_update_uses_existing_values_for_validation(self):
        pleasant = self.create_habit(is_pleasant=True, reward=None)
        habit = self.create_habit(reward=None, related_habit=pleasant)
        response = self.client.patch(
            reverse("habit-detail", args=(habit.id,)),
            {"reward": "Десерт"},
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class DocumentationAndCorsTests(APITestCase):
    def test_openapi_schema_and_swagger_are_available(self):
        self.assertEqual(self.client.get(reverse("schema")).status_code, 200)
        self.assertEqual(self.client.get(reverse("swagger-ui")).status_code, 200)

    def test_cors_header_for_allowed_origin(self):
        response = self.client.get(
            reverse("schema"), HTTP_ORIGIN="http://localhost:3000"
        )
        self.assertEqual(
            response.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:3000",
        )
