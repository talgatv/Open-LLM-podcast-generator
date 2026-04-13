from django.contrib import admin
from .models import Episode, LLMProvider


@admin.register(LLMProvider)
class LLMProviderAdmin(admin.ModelAdmin):
    list_display = ["name", "model_name", "is_default"]
    list_filter = ["is_default"]


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ["title", "topic", "status", "current_stage", "target_length", "created_at"]
    list_filter = ["status", "target_length", "language"]
    search_fields = ["title", "topic"]
    readonly_fields = [
        "character_bibles", "conflict_map", "story_spine",
        "script", "transcript", "audio_file",
        "current_stage", "status", "error_message",
    ]
