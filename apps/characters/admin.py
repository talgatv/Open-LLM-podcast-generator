from django.contrib import admin
from .models import Character


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ["name", "tts_voice", "is_preset", "language"]
    list_filter = ["is_preset", "tts_voice", "language"]
    search_fields = ["name", "bio"]
    prepopulated_fields = {"slug": ("name",)}
