import json
from pathlib import Path
from apps.generation.llm_client import llm_chat_json

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "character_bible.txt"


def generate_character_bible(character, topic, language, provider=None):
    """Generate a character bible for one character on a specific topic."""
    prompt_template = PROMPT_PATH.read_text()
    prompt = prompt_template.format(
        topic=topic,
        language=language,
        name=character.name,
        bio=character.bio,
        background=character.background,
        personality_traits=", ".join(character.personality_traits),
        speaking_style=character.speaking_style,
        emotional_triggers=character.emotional_triggers,
        blind_spots=character.blind_spots,
    )

    response = llm_chat_json(
        messages=[{"role": "user", "content": prompt}],
        provider=provider,
        max_tokens=3000,
    )
    return json.loads(response)


def generate_all_bibles(characters, topic, language, provider=None):
    """Generate character bibles for all characters."""
    bibles = {}
    for character in characters:
        bible = generate_character_bible(character, topic, language, provider)
        bibles[character.name] = bible
    return bibles
