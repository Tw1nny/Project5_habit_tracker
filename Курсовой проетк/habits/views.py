from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, viewsets

from .models import Habit
from .permissions import IsOwner
from .serializers import HabitSerializer


@extend_schema_view(
    list=extend_schema(summary="Список привычек текущего пользователя"),
    create=extend_schema(summary="Создание привычки"),
    retrieve=extend_schema(summary="Просмотр собственной привычки"),
    update=extend_schema(summary="Полное обновление собственной привычки"),
    partial_update=extend_schema(summary="Частичное обновление собственной привычки"),
    destroy=extend_schema(summary="Удаление собственной привычки"),
)
class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = (IsOwner,)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Habit.objects.none()
        if not self.request.user.is_authenticated:
            return Habit.objects.none()
        return Habit.objects.filter(user=self.request.user).select_related(
            "related_habit"
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@extend_schema(summary="Список публичных привычек")
class PublicHabitListView(generics.ListAPIView):
    serializer_class = HabitSerializer

    def get_queryset(self):
        return Habit.objects.filter(is_public=True).select_related(
            "user", "related_habit"
        )
