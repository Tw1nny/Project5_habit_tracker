from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Habit(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="habits",
        verbose_name="Пользователь",
    )
    place = models.CharField("Место", max_length=255)
    time = models.TimeField("Время")
    action = models.CharField("Действие", max_length=500)
    is_pleasant = models.BooleanField("Признак приятной привычки", default=False)
    related_habit = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="useful_habits",
        verbose_name="Связанная привычка",
    )
    periodicity = models.PositiveSmallIntegerField(
        "Периодичность в днях",
        default=1,
        validators=(MinValueValidator(1), MaxValueValidator(7)),
    )
    reward = models.CharField(
        "Вознаграждение", max_length=255, null=True, blank=True
    )
    duration = models.PositiveSmallIntegerField(
        "Время на выполнение в секундах",
        validators=(MinValueValidator(1), MaxValueValidator(120)),
    )
    is_public = models.BooleanField("Признак публичности", default=False)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата обновления", auto_now=True)
    last_notification_at = models.DateTimeField(
        "Последнее напоминание", null=True, blank=True, editable=False
    )

    class Meta:
        ordering = ("-created_at", "-id")
        verbose_name = "Привычка"
        verbose_name_plural = "Привычки"

    def __str__(self):
        habit_time = (
            self.time.strftime("%H:%M")
            if hasattr(self.time, "strftime")
            else str(self.time)[:5]
        )
        return f"Я буду {self.action} в {habit_time} в {self.place}"

    def clean(self):
        errors = {}
        if self.related_habit_id and self.reward:
            errors["reward"] = (
                "Нельзя одновременно указать вознаграждение и связанную привычку."
            )
        if self.related_habit_id and not self.related_habit.is_pleasant:
            errors["related_habit"] = (
                "Связанной может быть только приятная привычка."
            )
        if self.is_pleasant and (self.related_habit_id or self.reward):
            errors["is_pleasant"] = (
                "У приятной привычки не может быть вознаграждения "
                "или связанной привычки."
            )
        if self.duration is not None and not 1 <= self.duration <= 120:
            errors["duration"] = "Время выполнения должно быть от 1 до 120 секунд."
        if self.periodicity is not None and not 1 <= self.periodicity <= 7:
            errors["periodicity"] = "Периодичность должна быть от 1 до 7 дней."
        if errors:
            raise ValidationError(errors)
