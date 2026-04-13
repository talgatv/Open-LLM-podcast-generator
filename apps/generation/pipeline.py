import json
import logging
import tempfile
from pathlib import Path

from django.conf import settings

from apps.generation.stages.character_bible import generate_all_bibles
from apps.generation.stages.conflict_map import generate_conflict_map
from apps.generation.stages.story_spine import generate_story_spine
from apps.generation.stages.dialogue import generate_dialogue
from apps.generation.stages.quality_gate import review_script
from apps.tts.synthesizer import synthesize_script
from apps.tts.audio import concatenate_segments

logger = logging.getLogger(__name__)


def run_pipeline(episode):
    """
    Run the full podcast generation pipeline for an episode.
    Updates episode fields at each stage for progress tracking.
    """
    provider = episode.llm_provider
    topic = episode.topic
    language = episode.language
    characters = list(episode.characters.all())

    try:
        # Stage 1: Character Bibles
        episode.status = "generating"
        episode.current_stage = 1
        episode.save(update_fields=["status", "current_stage", "updated_at"])
        logger.info(f"Episode {episode.pk}: Stage 1 — Character Bible")

        bibles = generate_all_bibles(characters, topic, language, provider)
        episode.character_bibles = bibles
        episode.save(update_fields=["character_bibles", "updated_at"])

        # Stage 2: Conflict Map
        episode.current_stage = 2
        episode.save(update_fields=["current_stage", "updated_at"])
        logger.info(f"Episode {episode.pk}: Stage 2 — Conflict Map")

        conflict_map = generate_conflict_map(bibles, topic, language, provider)
        episode.conflict_map = conflict_map
        episode.save(update_fields=["conflict_map", "updated_at"])

        # Stage 3: Story Spine
        episode.current_stage = 3
        episode.save(update_fields=["current_stage", "updated_at"])
        logger.info(f"Episode {episode.pk}: Stage 3 — Story Spine")

        spine = generate_story_spine(
            bibles, conflict_map, topic, language, episode.target_length, provider
        )
        episode.story_spine = spine
        episode.title = spine.get("title", f"Podcast: {topic[:50]}")
        episode.save(update_fields=["story_spine", "title", "updated_at"])

        # Stage 4: Dialogue
        episode.current_stage = 4
        episode.save(update_fields=["current_stage", "updated_at"])
        logger.info(f"Episode {episode.pk}: Stage 4 — Dialogue")

        script = generate_dialogue(
            bibles, spine, topic, language, episode.target_length, provider
        )
        episode.script = script
        episode.save(update_fields=["script", "updated_at"])

        # Stage 5: Quality Gate
        episode.current_stage = 5
        episode.save(update_fields=["current_stage", "updated_at"])
        logger.info(f"Episode {episode.pk}: Stage 5 — Quality Gate")

        max_retries = 2
        for attempt in range(max_retries + 1):
            passed, review = review_script(script, bibles, topic, language, provider)
            if passed:
                break
            if attempt < max_retries:
                logger.info(
                    f"Episode {episode.pk}: Quality Gate failed (attempt {attempt + 1}), "
                    f"regenerating dialogue"
                )
                script = generate_dialogue(
                    bibles, spine, topic, language, episode.target_length, provider
                )
                episode.script = script
                episode.save(update_fields=["script", "updated_at"])

        # Stage 6: TTS Synthesis
        episode.current_stage = 6
        episode.save(update_fields=["current_stage", "updated_at"])
        logger.info(f"Episode {episode.pk}: Stage 6 — TTS Synthesis")

        voice_map = {char.name: char.tts_voice for char in characters}
        style_map = {char.name: f"Speak in Russian. {char.speaking_style}" for char in characters}

        with tempfile.TemporaryDirectory() as tmp_dir:
            segments = synthesize_script(script, voice_map, tmp_dir, style_map=style_map)

            output_filename = f"episode_{episode.pk}.mp3"
            output_path = Path(settings.MEDIA_ROOT) / "podcasts" / "audio" / output_filename
            concatenate_segments(segments, output_path)

            episode.audio_file.name = f"podcasts/audio/{output_filename}"

        # Generate transcript
        transcript_lines = []
        for line in script:
            speaker = line["speaker"]
            text = line["text"]
            transcript_lines.append(f"**{speaker}:** {text}")
        episode.transcript = "\n\n".join(transcript_lines)

        # Done
        episode.status = "completed"
        episode.save(update_fields=[
            "audio_file", "transcript", "status", "current_stage", "updated_at"
        ])
        logger.info(f"Episode {episode.pk}: Completed successfully")

    except Exception as e:
        logger.exception(f"Episode {episode.pk}: Pipeline failed")
        episode.status = "failed"
        episode.error_message = str(e)
        episode.save(update_fields=["status", "error_message", "updated_at"])
        raise
