#!/usr/bin/env python3
"""Test script to run podcast generation pipeline directly (without Celery)."""
import django
import os
import sys

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
django.setup()

from apps.podcasts.models import Episode, LLMProvider
from apps.characters.models import Character
from apps.generation.pipeline import run_pipeline


def main():
    topic = sys.argv[1] if len(sys.argv) > 1 else "How AI is changing the way we learn new skills"
    length = sys.argv[2] if len(sys.argv) > 2 else "short"
    language = sys.argv[3] if len(sys.argv) > 3 else "ru"

    # Pick 2 characters
    chars = Character.objects.filter(is_preset=True)[:2]
    provider = LLMProvider.objects.filter(is_default=True).first()

    print(f"Topic: {topic}")
    print(f"Length: {length}")
    print(f"Language: {language}")
    print(f"Characters: {', '.join(c.name for c in chars)}")
    print(f"Provider: {provider}")
    print("=" * 60)

    episode = Episode.objects.create(
        topic=topic,
        target_length=length,
        language=language,
        llm_provider=provider,
    )
    episode.characters.set(chars)

    print(f"Episode #{episode.pk} created. Running pipeline...\n")

    try:
        run_pipeline(episode)
        episode.refresh_from_db()
        print("\n" + "=" * 60)
        print(f"SUCCESS! Episode #{episode.pk}")
        print(f"Title: {episode.title}")
        print(f"Status: {episode.status}")
        print(f"Audio: {episode.audio_file.name if episode.audio_file else 'N/A'}")
        print(f"Transcript length: {len(episode.transcript)} chars")
        print(f"\nFirst 500 chars of transcript:")
        print(episode.transcript[:500])
    except Exception as e:
        episode.refresh_from_db()
        print(f"\nFAILED at stage {episode.current_stage} ({episode.stage_name})")
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
