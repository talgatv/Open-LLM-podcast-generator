from rest_framework import serializers
from .models import Episode, LLMProvider


class LLMProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = LLMProvider
        fields = ["id", "name", "model_name", "is_default"]


class EpisodeCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Episode
        fields = ["topic", "characters", "target_length", "language", "llm_provider"]

    def validate_characters(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("Select at least 2 characters.")
        if len(value) > 3:
            raise serializers.ValidationError("Select at most 3 characters.")
        return value


class EpisodeListSerializer(serializers.ModelSerializer):
    stage_name = serializers.ReadOnlyField()
    progress = serializers.ReadOnlyField()

    class Meta:
        model = Episode
        fields = [
            "id", "title", "topic", "status", "current_stage",
            "stage_name", "progress", "target_length", "language",
            "created_at",
        ]


class EpisodeDetailSerializer(serializers.ModelSerializer):
    stage_name = serializers.ReadOnlyField()
    progress = serializers.ReadOnlyField()
    characters = serializers.StringRelatedField(many=True)

    class Meta:
        model = Episode
        fields = [
            "id", "title", "topic", "status", "current_stage",
            "stage_name", "progress", "target_length", "language",
            "characters", "character_bibles", "conflict_map",
            "story_spine", "script", "transcript",
            "audio_file", "error_message",
            "created_at", "updated_at",
        ]


class EpisodeStatusSerializer(serializers.ModelSerializer):
    stage_name = serializers.ReadOnlyField()
    progress = serializers.ReadOnlyField()

    class Meta:
        model = Episode
        fields = ["id", "status", "current_stage", "stage_name", "progress"]
