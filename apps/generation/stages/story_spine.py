import json
from pathlib import Path
from apps.generation.llm_client import llm_chat_json

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "story_spine.txt"


def generate_story_spine(character_bibles, conflict_map, topic, language, target_length, provider=None):
    """Generate a story spine (beat sheet) for the episode."""
    prompt_template = PROMPT_PATH.read_text()
    prompt = prompt_template.format(
        topic=topic,
        language=language,
        target_length=target_length,
        character_bibles_json=json.dumps(character_bibles, ensure_ascii=False, indent=2),
        conflict_map_json=json.dumps(conflict_map, ensure_ascii=False, indent=2),
    )

    response = llm_chat_json(
        messages=[{"role": "user", "content": prompt}],
        provider=provider,
        max_tokens=3000,
    )
    return json.loads(response)
