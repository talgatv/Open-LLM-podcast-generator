import json
import logging
from pathlib import Path
from apps.generation.llm_client import llm_chat_json, estimate_tokens, get_context_window

logger = logging.getLogger(__name__)

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"
DRIVER_PROMPT_PATH = PROMPTS_DIR / "dialogue_driver.txt"
REACTOR_PROMPT_PATH = PROMPTS_DIR / "dialogue_reactor.txt"

WORD_TARGETS = {
    "short": 1000,
    "medium": 3000,
    "long": 6000,
}

# Reserve tokens for: LLM output + safety margin
OUTPUT_RESERVE_TOKENS = 5000


def _extract_dialogue(data):
    """Extract dialogue list from LLM response."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("dialogue", "lines", "script"):
            if key in data and isinstance(data[key], list):
                return data[key]
        for v in data.values():
            if isinstance(v, list):
                return v
    raise ValueError(f"Unexpected dialogue response format: {type(data)}")


def _build_history(dialogue_so_far, max_tokens):
    """
    Build dialogue history that fits within max_tokens.
    Recent lines have priority — older lines get trimmed first.
    """
    if not dialogue_so_far:
        return "(Это начало подкаста — предыдущего диалога нет)"

    # Start from most recent, add lines until we hit the token budget
    full_lines = []
    for line in dialogue_so_far:
        full_lines.append(f'{line["speaker"]}: {line["text"]}')

    # Try fitting all lines
    full_text = "\n".join(full_lines)
    if estimate_tokens(full_text) <= max_tokens:
        return full_text

    # Too big — keep all recent lines, summarize older ones
    # Strategy: recent lines get full text, older lines get truncated
    result_parts = []
    tokens_used = 0

    # Always include last 10 lines in full
    recent_count = min(10, len(full_lines))
    recent = full_lines[-recent_count:]
    recent_text = "\n".join(recent)
    tokens_used = estimate_tokens(recent_text)

    # Fill remaining budget with older lines (truncated to 100 chars each)
    older = full_lines[:-recent_count]
    if older:
        truncated_older = []
        for line in older:
            short = line[:100] + "..." if len(line) > 100 else line
            line_tokens = estimate_tokens(short)
            if tokens_used + line_tokens > max_tokens:
                break
            truncated_older.append(short)
            tokens_used += line_tokens

        if truncated_older:
            result_parts.append("[РАНЕЕ В ПОДКАСТЕ:]")
            result_parts.extend(truncated_older)
            skipped = len(older) - len(truncated_older)
            if skipped > 0:
                result_parts.append(f"[...ещё {skipped} реплик опущено...]")

    result_parts.append("\n[ПОСЛЕДНИЕ РЕПЛИКИ:]")
    result_parts.extend(recent)

    return "\n".join(result_parts)


def _format_driver_lines_text(driver_lines):
    """Format driver lines as readable text for the reactor to 'hear'."""
    parts = []
    for line in driver_lines:
        direction = f' [{line["direction"]}]' if line.get("direction") else ""
        parts.append(f'{line["speaker"]}:{direction} "{line["text"]}"')
    return "\n\n".join(parts)


def _collect_used_reactions(dialogue_so_far, reactor_name):
    """Collect first phrases of reactor's lines to prevent repetition."""
    used = []
    for line in dialogue_so_far:
        if line["speaker"] == reactor_name:
            words = line["text"].split()[:8]
            used.append(" ".join(words))
    return used


def _calc_history_budget(prompt_template, fixed_content, context_window):
    """
    Calculate how many tokens we can spend on dialogue history.

    context_window - output_reserve - prompt_template - fixed_content = history_budget
    """
    template_tokens = estimate_tokens(prompt_template)
    fixed_tokens = estimate_tokens(fixed_content)
    available = context_window - OUTPUT_RESERVE_TOKENS - template_tokens - fixed_tokens
    # At minimum allow 500 tokens for some history
    return max(500, available)


def generate_dialogue(character_bibles, story_spine, topic, language, target_length, provider=None):
    """Generate podcast dialogue with two-phase per beat for genuine reactions."""
    target_words = WORD_TARGETS.get(target_length, 3000)
    driver_template = DRIVER_PROMPT_PATH.read_text()
    reactor_template = REACTOR_PROMPT_PATH.read_text()
    context_window = get_context_window(provider)

    beats = story_spine.get("beats", [])
    if not beats:
        raise ValueError("Story spine has no beats")

    total_target = story_spine.get("total_target_words", target_words)
    words_per_beat = total_target // len(beats)
    all_names = list(character_bibles.keys())

    # Pre-serialize bibles (used in every call)
    bibles_json = {
        name: json.dumps(bible, ensure_ascii=False, indent=2)
        for name, bible in character_bibles.items()
    }

    full_dialogue = []

    logger.info(
        f"Starting dialogue generation: {len(beats)} beats, "
        f"target {target_words} words, context window {context_window} tokens"
    )

    for i, beat in enumerate(beats):
        beat_target = max(beat.get("target_words", words_per_beat), 200)
        driver_name = beat.get("driver", all_names[0])
        reactor_names = [n for n in all_names if n != driver_name]
        reactor_name = reactor_names[0] if reactor_names else all_names[-1]

        driver_words = int(beat_target * 0.4)
        reactor_words = int(beat_target * 0.6)
        reactor_min_lines = max(4, reactor_words // 60)

        beat_json = json.dumps(beat, ensure_ascii=False, indent=2)

        logger.info(
            f"Beat {i+1}/{len(beats)} [{beat.get('phase', '?')}]: "
            f"driver={driver_name}, reactor={reactor_name}, target={beat_target}w"
        )

        # === PHASE 1: Driver speaks ===
        # Calculate how much history fits in the driver prompt
        driver_fixed = bibles_json[driver_name] + beat_json + topic + language
        driver_history_budget = _calc_history_budget(
            driver_template, driver_fixed, context_window
        )
        driver_history = _build_history(full_dialogue, driver_history_budget)

        driver_prompt = driver_template.format(
            topic=topic,
            language=language,
            driver_name=driver_name,
            driver_bible_json=bibles_json[driver_name],
            beat_json=beat_json,
            previous_dialogue=driver_history,
            driver_target_words=driver_words,
        )

        logger.info(
            f"  Driver prompt: ~{estimate_tokens(driver_prompt)} tokens "
            f"(history budget: {driver_history_budget}, used: ~{estimate_tokens(driver_history)})"
        )

        driver_response = llm_chat_json(
            messages=[{"role": "user", "content": driver_prompt}],
            provider=provider,
            max_tokens=2000,
            temperature=0.85,
        )
        driver_lines = _extract_dialogue(json.loads(driver_response))
        driver_word_count = sum(len(l["text"].split()) for l in driver_lines)
        logger.info(f"  Phase 1 (driver): {len(driver_lines)} lines, {driver_word_count} words")

        # === PHASE 2: Reactor responds ===
        used_reactions = _collect_used_reactions(full_dialogue, reactor_name)
        used_reactions_text = "\n".join(f'- "{r}..."' for r in used_reactions) if used_reactions else "(пока не было реакций)"
        driver_lines_text = _format_driver_lines_text(driver_lines)

        # Calculate history budget for reactor prompt (includes more data)
        reactor_fixed = (
            bibles_json[reactor_name] + bibles_json[driver_name] +
            beat_json + driver_lines_text + used_reactions_text + topic + language
        )
        reactor_history_budget = _calc_history_budget(
            reactor_template, reactor_fixed, context_window
        )
        reactor_history = _build_history(full_dialogue, reactor_history_budget)

        reactor_prompt = reactor_template.format(
            topic=topic,
            language=language,
            reactor_name=reactor_name,
            driver_name=driver_name,
            reactor_bible_json=bibles_json[reactor_name],
            driver_bible_json=bibles_json[driver_name],
            beat_json=beat_json,
            driver_lines_text=driver_lines_text,
            previous_dialogue=reactor_history,
            used_reactions=used_reactions_text,
            reactor_target_words=reactor_words,
            reactor_min_lines=reactor_min_lines,
        )

        logger.info(
            f"  Reactor prompt: ~{estimate_tokens(reactor_prompt)} tokens "
            f"(history budget: {reactor_history_budget}, used: ~{estimate_tokens(reactor_history)})"
        )

        reactor_response = llm_chat_json(
            messages=[{"role": "user", "content": reactor_prompt}],
            provider=provider,
            max_tokens=4000,
            temperature=0.9,
        )
        reactor_lines = _extract_dialogue(json.loads(reactor_response))
        reactor_word_count = sum(len(l["text"].split()) for l in reactor_lines)
        logger.info(f"  Phase 2 (reactor): {len(reactor_lines)} lines, {reactor_word_count} words")

        # Combine
        full_dialogue.extend(driver_lines)
        full_dialogue.extend(reactor_lines)

    total_words = sum(len(line["text"].split()) for line in full_dialogue)
    logger.info(
        f"Total dialogue: {len(full_dialogue)} lines, {total_words} words "
        f"(target: {target_words}), total history managed within {context_window} token window"
    )

    return full_dialogue
