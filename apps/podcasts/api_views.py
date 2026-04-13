from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import FileResponse

from .models import Episode, LLMProvider
from .serializers import (
    EpisodeCreateSerializer,
    EpisodeListSerializer,
    EpisodeDetailSerializer,
    EpisodeStatusSerializer,
    LLMProviderSerializer,
)
from .tasks import generate_podcast_task


class EpisodeViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            return Episode.objects.filter(created_by=user)
        return Episode.objects.all()

    def get_serializer_class(self):
        if self.action == "create":
            return EpisodeCreateSerializer
        if self.action == "list":
            return EpisodeListSerializer
        return EpisodeDetailSerializer

    def perform_create(self, serializer):
        episode = serializer.save(
            created_by=self.request.user if self.request.user.is_authenticated else None,
        )
        # If no provider specified, use default
        if not episode.llm_provider:
            default_provider = LLMProvider.objects.filter(is_default=True).first()
            if default_provider:
                episode.llm_provider = default_provider
                episode.save(update_fields=["llm_provider"])

        # Kick off the pipeline
        generate_podcast_task.delay(episode.pk)

    @action(detail=True, methods=["get"])
    def status(self, request, pk=None):
        episode = self.get_object()
        serializer = EpisodeStatusSerializer(episode)
        return Response(serializer.data)

    @action(detail=True, methods=["get"])
    def audio(self, request, pk=None):
        episode = self.get_object()
        if not episode.audio_file:
            return Response(
                {"error": "Audio not yet generated"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return FileResponse(
            episode.audio_file.open("rb"),
            content_type="audio/mpeg",
            as_attachment=True,
            filename=f"{episode.title or 'podcast'}.mp3",
        )

    @action(detail=True, methods=["get"])
    def transcript(self, request, pk=None):
        episode = self.get_object()
        if not episode.transcript:
            return Response(
                {"error": "Transcript not yet generated"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"transcript": episode.transcript})


class LLMProviderViewSet(
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = LLMProvider.objects.all()
    serializer_class = LLMProviderSerializer
