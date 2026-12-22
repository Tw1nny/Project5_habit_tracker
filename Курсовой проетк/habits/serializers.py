from rest_framework import serializers

from .models import Habit


class HabitSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Habit
        fields = (
            "id",
            "user",
            "place",
            "time",
            "action",
            "is_pleasant",
            "related_habit",
            "periodicity",
            "reward",
            "duration",
            "is_public",
            "created_at",
            "updated_at",
            "last_notification_at",
        )
        read_only_fields = (
            "id",
            "user",
            "created_at",
            "updated_at",
            "last_notification_at",
        )

    def validate(self, attrs):
        instance = self.instance
        related_habit = attrs.get(
            "related_habit",
            instance.related_habit if instance else None,
        )
        reward = attrs.get("reward", instance.reward if instance else None)
        is_pleasant = attrs.get(
            "is_pleasant", instance.is_pleasant if instance else False
        )

        if related_habit and reward:
            raise serializers.ValidationError(
                {
                    "reward": (
                        "Нельзя одновременно указать вознаграждение "
                        "и связанную привычку."
                    )
                }
            )
        if related_habit and not related_habit.is_pleasant:
            raise serializers.ValidationError(
                {"related_habit": "Связанной может быть только приятная привычка."}
            )
        if is_pleasant and (related_habit or reward):
            raise serializers.ValidationError(
                {
                    "is_pleasant": (
                        "У приятной привычки не может быть вознаграждения "
                        "или связанной привычки."
                    )
                }
            )
        return attrs
