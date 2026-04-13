import json
from pathlib import Path
from apps.generation.llm_client import llm_chat_json

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "conflict_map.txt"


def generate_conflict_map(character_bibles, topic, language, provider=None):
    """Generate a conflict map from character bibles."""
    prompt_template = PROMPT_PATH.read_text()
    prompt = prompt_template.format(
        topic=topic,
        language=language,
        num_characters=len(character_bibles),
        character_bibles_json=json.dumps(character_bibles, ensure_ascii=False, indent=2),
    )

    response = llm_chat_json(
        messages=[{"role": "user", "content": prompt}],
        provider=provider,
        max_tokens=3000,
    )
    return json.loads(response)
