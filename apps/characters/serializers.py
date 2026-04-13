from rest_framework import serializers
from .models import Character


class CharacterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Character
        fields = [
            "id", "name", "slug", "bio", "background",
            "personality_traits", "speaking_style",
            "emotional_triggers", "blind_spots",
            "tts_voice", "is_preset", "language",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "is_preset", "created_at", "updated_at"]
