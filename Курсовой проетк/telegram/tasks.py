from datetime import timedelta

import requests
from celery import shared_task
from django.utils import timezone

from habits.models import Habit

from .services import send_telegram_message


def is_habit_due(habit, now):
    """Return whether the habit's next notification day has arrived."""
    if habit.last_notification_at:
        next_date = timezone.localdate(habit.last_notification_at) + timedelta(
            days=habit.periodicity
        )
    else:
        next_date = timezone.localdate(habit.created_at) + timedelta(
            days=habit.periodicity - 1
        )
    return timezone.localdate(now) >= next_date


@shared_task(
    bind=True,
    autoretry_for=(requests.RequestException,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_habit_reminder(self, habit_id):
    try:
        habit = Habit.objects.select_related("user").get(pk=habit_id)
    except Habit.DoesNotExist:
        return False

    if not habit.user.telegram_chat_id:
        return False

    send_telegram_message(habit.user.telegram_chat_id, str(habit))
    habit.last_notification_at = timezone.now()
    habit.save(update_fields=("last_notification_at",))
    return True


@shared_task
def check_habits_to_send():
    now = timezone.localtime()
    habits = Habit.objects.filter(
        time__hour=now.hour,
        time__minute=now.minute,
    ).exclude(user__telegram_chat_id="").select_related("user")

    sent_count = 0
    for habit in habits:
        if is_habit_due(habit, now):
            send_habit_reminder.delay(habit.id)
            sent_count += 1
    return sent_count
