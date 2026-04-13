from django.conf import settings
from django.db import models


class Character(models.Model):
    TTS_VOICE_CHOICES = [
        ("alloy", "Alloy"),
        ("ash", "Ash"),
        ("ballad", "Ballad"),
        ("coral", "Coral"),
        ("echo", "Echo"),
        ("fable", "Fable"),
        ("nova", "Nova"),
        ("onyx", "Onyx"),
        ("sage", "Sage"),
        ("shimmer", "Shimmer"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    bio = models.TextField(help_text="Short biography")
    background = models.TextField(help_text="Life experience, profession, key events")
    personality_traits = models.JSONField(
        default=list, help_text='List of traits, e.g. ["ironic", "direct"]'
    )
    speaking_style = models.TextField(
        help_text="Speech patterns description"
    )
    emotional_triggers = models.TextField(
        help_text="What emotionally sets them off"
    )
    blind_spots = models.TextField(
        help_text="Biases and blind spots"
    )
    tts_voice = models.CharField(
        max_length=50, choices=TTS_VOICE_CHOICES, default="alloy"
    )
    is_preset = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="characters",
    )
    language = models.CharField(max_length=10, default="en")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-is_preset", "name"]
