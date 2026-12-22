from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    telegram_chat_id = models.CharField(
        "Telegram Chat ID", max_length=64, blank=True, default=""
    )

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"
