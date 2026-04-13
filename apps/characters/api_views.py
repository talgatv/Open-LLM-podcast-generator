from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied
from .models import Character
from .serializers import CharacterSerializer


class CharacterViewSet(viewsets.ModelViewSet):
    serializer_class = CharacterSerializer

    def get_queryset(self):
        """Return preset characters + user's own characters."""
        from django.db.models import Q
        user = self.request.user
        if user.is_authenticated:
            return Character.objects.filter(
                Q(is_preset=True) | Q(created_by=user)
            )
        return Character.objects.filter(is_preset=True)

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user if self.request.user.is_authenticated else None,
            is_preset=False,
        )

    def perform_update(self, serializer):
        if serializer.instance.is_preset:
            raise PermissionDenied("Cannot modify preset characters.")
        if (
            serializer.instance.created_by
            and serializer.instance.created_by != self.request.user
        ):
            raise PermissionDenied("Cannot modify another user's character.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.is_preset:
            raise PermissionDenied("Cannot delete preset characters.")
        if instance.created_by and instance.created_by != self.request.user:
            raise PermissionDenied("Cannot delete another user's character.")
        instance.delete()
