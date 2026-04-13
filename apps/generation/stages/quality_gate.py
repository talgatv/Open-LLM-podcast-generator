import json
from pathlib import Path
from apps.generation.llm_client import llm_chat_json

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "quality_gate.txt"


def review_script(script, character_bibles, topic, language, provider=None):
    """Review a generated script for quality. Returns (passed, review_data)."""
    prompt_template = PROMPT_PATH.read_text()
    prompt = prompt_template.format(
        topic=topic,
        language=language,
        character_bibles_json=json.dumps(character_bibles, ensure_ascii=False, indent=2),
        script_json=json.dumps(script, ensure_ascii=False, indent=2),
    )

    response = llm_chat_json(
        messages=[{"role": "user", "content": prompt}],
        provider=provider,
        max_tokens=3000,
    )
    review = json.loads(response)
    return review.get("passed", False), review
