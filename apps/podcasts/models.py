from django.conf import settings
from django.db import models


class LLMProvider(models.Model):
    name = models.CharField(max_length=200)
    api_base_url = models.URLField()
    api_key = models.CharField(max_length=500)
    model_name = models.CharField(max_length=200)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.model_name})"

    class Meta:
        ordering = ["-is_default", "name"]

    def save(self, *args, **kwargs):
        if self.is_default:
            LLMProvider.objects.filter(is_default=True).exclude(pk=self.pk).update(
                is_default=False
            )
        super().save(*args, **kwargs)


class Episode(models.Model):
    LENGTH_CHOICES = [
        ("short", "Short (3-5 min)"),
        ("medium", "Medium (10-15 min)"),
        ("long", "Long (20-30 min)"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("generating", "Generating"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]
    STAGE_NAMES = {
        1: "Character Bible",
        2: "Conflict Map",
        3: "Story Spine",
        4: "Dialogue",
        5: "Quality Gate",
        6: "TTS Synthesis",
    }

    title = models.CharField(max_length=500, blank=True)
    topic = models.TextField()
    language = models.CharField(max_length=10, default="ru")
    target_length = models.CharField(max_length=10, choices=LENGTH_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    current_stage = models.IntegerField(default=0)
    characters = models.ManyToManyField(
        "characters.Character", related_name="episodes"
    )
    character_bibles = models.JSONField(default=dict, blank=True)
    conflict_map = models.JSONField(default=dict, blank=True)
    story_spine = models.JSONField(default=dict, blank=True)
    script = models.JSONField(default=list, blank=True)
    transcript = models.TextField(blank=True)
    audio_file = models.FileField(upload_to="podcasts/audio/", blank=True)
    error_message = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="episodes",
    )
    llm_provider = models.ForeignKey(
        LLMProvider,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title or f"Episode on: {self.topic[:50]}"

    @property
    def stage_name(self):
        return self.STAGE_NAMES.get(self.current_stage, "Waiting")

    @property
    def progress(self):
        if self.current_stage == 0:
            return "0/6"
        return f"{self.current_stage}/6"

    class Meta:
        ordering = ["-created_at"]
