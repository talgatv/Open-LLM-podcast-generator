import re
import logging
from pathlib import Path
from openai import OpenAI
from django.conf import settings

logger = logging.getLogger(__name__)


def _get_client():
    return OpenAI(api_key=settings.OPENAI_API_KEY)


def _clean_text(text):
    """Remove stage directions and markers from dialogue text."""
    text = re.sub(r'\[.*?\]', '', text)
    text = text.strip().lstrip('—').strip()
    return text


def synthesize_line(text, voice, output_path, instructions=None):
    """Synthesize a single line of dialogue using GPT-4o-mini-tts."""
    client = _get_client()

    kwargs = {
        "model": "gpt-4o-mini-tts",
        "voice": voice,
        "input": text,
    }
    if instructions:
        kwargs["instructions"] = instructions

    response = client.audio.speech.create(**kwargs)
    response.stream_to_file(str(output_path))
    return output_path


def synthesize_script(script, voice_map, output_dir, style_map=None):
    """
    Synthesize all lines of a script using OpenAI TTS.

    Args:
        script: list of {"speaker": str, "text": str, "emotion": str, ...}
        voice_map: dict of {character_name: openai_voice}
        output_dir: Path to save individual audio files
        style_map: dict of {character_name: style_instructions} (optional)

    Returns:
        list of Paths to audio segment files in order
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    segments = []

    for i, line in enumerate(script):
        speaker = line["speaker"]
        text = line["text"]
        voice = voice_map.get(speaker, "alloy")
        emotion = line.get("emotion", "neutral")

        clean_text = _clean_text(text)
        if not clean_text:
            continue

        # Build style instructions from emotion + character style
        instructions = style_map.get(speaker, "") if style_map else ""
        if emotion and emotion != "neutral":
            emotion_hints = {
                "excited": "Speak with energy and enthusiasm.",
                "frustrated": "Speak with frustration and tension in your voice.",
                "amused": "Speak with a warm smile, slightly playful.",
                "vulnerable": "Speak softly, with vulnerability and sincerity.",
                "provocative": "Speak with confidence and a slight challenge in your tone.",
                "thoughtful": "Speak slowly and reflectively.",
                "heated": "Speak with passion and intensity.",
                "surprised": "Speak with genuine surprise and disbelief.",
                "warm": "Speak warmly and kindly.",
            }
            hint = emotion_hints.get(emotion, "")
            if hint:
                instructions = f"{instructions} {hint}".strip()

        segment_path = output_dir / f"segment_{i:04d}.mp3"
        logger.info(f"Synthesizing line {i+1}/{len(script)}: {speaker} ({voice}) [{emotion}]")
        synthesize_line(clean_text, voice, segment_path, instructions or None)
        segments.append(segment_path)

    return segments
