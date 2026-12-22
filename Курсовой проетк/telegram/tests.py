from datetime import timedelta
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from habits.models import Habit
from habits.tests import habit_data

from .services import send_telegram_message
from .tasks import check_habits_to_send, is_habit_due, send_habit_reminder

User = get_user_model()


class TelegramServiceTests(TestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="test-token")
    @patch("telegram.services.requests.post")
    def test_send_message(self, post_mock):
        response = Mock()
        response.json.return_value = {"ok": True}
        post_mock.return_value = response

        result = send_telegram_message("123", "Напоминание")

        self.assertEqual(result, {"ok": True})
        response.raise_for_status.assert_called_once()
        post_mock.assert_called_once_with(
            "https://api.telegram.org/bottest-token/sendMessage",
            json={"chat_id": "123", "text": "Напоминание"},
            timeout=10,
        )

    @override_settings(TELEGRAM_BOT_TOKEN="")
    def test_missing_token_raises_clear_error(self):
        with self.assertRaisesMessage(RuntimeError, "TELEGRAM_BOT_TOKEN"):
            send_telegram_message("123", "Напоминание")


class TelegramTaskTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owner",
            password="StrongPass123!",
            telegram_chat_id="123456",
        )
        self.habit = Habit.objects.create(
            user=self.user,
            **habit_data(time=timezone.localtime().strftime("%H:%M:%S")),
        )

    @patch("telegram.tasks.send_telegram_message")
    def test_send_habit_reminder_updates_notification_time(self, send_mock):
        self.assertTrue(send_habit_reminder.run(self.habit.id))
        send_mock.assert_called_once()
        self.habit.refresh_from_db()
        self.assertIsNotNone(self.habit.last_notification_at)

    @patch("telegram.tasks.send_telegram_message")
    def test_send_habit_reminder_without_chat_id(self, send_mock):
        self.user.telegram_chat_id = ""
        self.user.save()
        self.assertFalse(send_habit_reminder.run(self.habit.id))
        send_mock.assert_not_called()

    def test_send_habit_reminder_for_deleted_habit(self):
        self.assertFalse(send_habit_reminder.run(999999))

    @patch("telegram.tasks.send_habit_reminder.delay")
    def test_periodic_check_queues_due_habit(self, delay_mock):
        self.assertEqual(check_habits_to_send.run(), 1)
        delay_mock.assert_called_once_with(self.habit.id)

    @patch("telegram.tasks.send_telegram_message")
    @patch("telegram.tasks.send_habit_reminder.delay")
    def test_periodic_check_skips_not_due_habit(self, delay_mock, send_mock):
        self.habit.periodicity = 7
        self.habit.last_notification_at = timezone.now()
        self.habit.save()
        self.assertEqual(check_habits_to_send.run(), 0)
        delay_mock.assert_not_called()

    def test_is_habit_due_uses_periodicity(self):
        now = timezone.now()
        self.habit.last_notification_at = now - timedelta(days=1)
        self.habit.periodicity = 2
        self.assertFalse(is_habit_due(self.habit, now))
        self.habit.last_notification_at = now - timedelta(days=2)
        self.assertTrue(is_habit_due(self.habit, now))
