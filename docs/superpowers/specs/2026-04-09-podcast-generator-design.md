# Open Podcast Generator — Design Spec

## Overview

Django-based service that generates engaging, character-driven podcasts on any topic. The core insight: interesting podcasts come from hosts sharing lived experience — not information exchange. The system builds deep character profiles first, finds natural conflicts between them, constructs a narrative arc, and only then generates dialogue. Each line of dialogue is rooted in a character's personal experience.

**Stack:** Django + Celery + Redis + PostgreSQL + OpenAI TTS  
**LLM:** Configurable via OpenAI-compatible API (OpenRouter, local models)

## Architecture

Monolith with Celery for async task processing. Two entry points: Web UI (Django Templates + HTMX) and REST API (DRF).

### Django Apps

- **characters** — Character model, preset library, user-created characters
- **podcasts** — Episode model, views, API endpoints
- **generation** — Pipeline orchestration, LLM stages, prompts, LLM client
- **tts** — OpenAI TTS synthesis, audio concatenation (pydub)

### Infrastructure

- **PostgreSQL** — Characters, Episodes, LLM Providers
- **Redis** — Celery broker + progress tracking
- **File Storage** — Generated MP3 audio + transcripts (media/)
- **LLM APIs** — Via OpenAI-compatible client (OpenRouter, direct, local)

## Data Models

### Character

| Field | Type | Description |
|-------|------|-------------|
| name | CharField | Display name ("Mark Weber") |
| slug | SlugField | URL-friendly identifier |
| bio | TextField | Short biography |
| background | TextField | Life experience, profession, key events |
| personality_traits | JSONField | List of traits ["ironic", "direct"] |
| speaking_style | TextField | Speech patterns ("interrupts, uses cooking metaphors") |
| emotional_triggers | TextField | What sets them off ("injustice", "hypocrisy") |
| blind_spots | TextField | Biases, blind spots |
| tts_voice | CharField | OpenAI TTS voice (alloy/echo/fable/nova/onyx/shimmer) |
| is_preset | BooleanField | From library or user-created |
| created_by | ForeignKey(User) | Null for presets |
| language | CharField | Primary language |

### Episode

| Field | Type | Description |
|-------|------|-------------|
| title | CharField | Episode title |
| topic | TextField | User-provided topic |
| language | CharField | Podcast language |
| target_length | CharField | Choices: "short" (3-5 min), "medium" (10-15 min), "long" (20-30 min) |
| status | CharField | pending / generating / completed / failed |
| current_stage | IntegerField | Current pipeline stage (1-6) |
| characters | ManyToManyField(Character) | 2-3 hosts |
| character_bibles | JSONField | Generated character bibles for this episode |
| conflict_map | JSONField | Conflict map between hosts |
| story_spine | JSONField | Narrative arc beat sheet |
| script | TextField | Final dialogue script |
| transcript | TextField | Formatted transcript |
| audio_file | FileField | Final MP3 |
| created_by | ForeignKey(User) | |
| llm_provider | ForeignKey(LLMProvider) | Which provider was used |
| created_at | DateTimeField | |
| updated_at | DateTimeField | |

### LLMProvider

| Field | Type | Description |
|-------|------|-------------|
| name | CharField | "OpenRouter", "Local LLM" |
| api_base_url | URLField | API endpoint URL |
| api_key | CharField | Encrypted API key |
| model_name | CharField | "gpt-4o", "claude-sonnet-4-20250514", etc. |
| is_default | BooleanField | Default provider |

## Generation Pipeline

The pipeline is a Celery chain of 6 tasks. Each task saves its output to the Episode model, enabling progress tracking and debugging.

### Stage 1: Character Bible Generator

- **Input:** Topic + Character profiles from DB
- **LLM generates:** For each host, 3-5 specific life stories connected to the topic, emotional stakes, what they'll fight for in this conversation
- **Output:** Enriched character profiles with topic-specific backstories
- **Key principle:** Stories must be SPECIFIC, not generic. Not "technology is changing" but "I was in the server room at 3am when..."

### Stage 2: Conflict Map

- **Input:** Character Bibles from Stage 1
- **LLM generates:** Where hosts naturally clash, which story from Host A shocks Host B, emotional tension points with intensity ratings
- **Output:** List of conflict points between character pairs
- **Key principle:** Conflict comes from different lived experiences leading to opposing conclusions, not artificial disagreement

### Stage 3: Story Spine

- **Input:** Character Bibles + Conflict Map
- **LLM generates:** Narrative arc structured as a beat sheet:
  - **Hook** — provocative claim or story that grabs attention
  - **Rising tension** — experience clash, deepening exploration
  - **Climax** — key conflict moment or breakthrough insight
  - **Resolution** — synthesis, new understanding from both sides
- **Output:** Ordered list of story beats with assigned characters and timing
- **Key principle:** Structure like a screenplay — every beat must earn the next

### Stage 4: Dialogue Generator

- **Input:** Character Bibles + Story Spine beat sheet
- **LLM generates:** Actual dialogue following the beat sheet. Each line rooted in character experience. Natural speech — interruptions, tangents, emotional markers.
- **Output:** Structured script — list of `{speaker, text, emotion, direction}`
- **Key principle:** Never "I think that..." — always "When I was..." / "I remember..." / specific anecdotes

### Stage 5: Quality Gate

- **Input:** Generated dialogue script
- **LLM reviews against criteria:**
  - Generic/Wikipedia-like lines? → flag for rewrite
  - All hosts sound distinctly different? → check voice consistency
  - Personal stories present in dialogue? → verify experience anchoring
  - Emotional variety? (humor, surprise, frustration, insight) → check range
  - Natural speech patterns? → verify not essay-like
- **Output:** Approved script, or sends back to Stage 4 (max 2 retries)

### Stage 6: TTS Synthesis

- **Input:** Approved script + Character voice mappings from DB
- **Process:**
  1. For each dialogue line, call OpenAI TTS with character's assigned voice
  2. Concatenate audio segments into final MP3 (via pydub)
  3. Generate timestamped transcript from script + audio durations
- **Output:** Final MP3 audio file + synced transcript

## API Endpoints

```
# Characters
GET    /api/characters/              — list characters (preset + own)
POST   /api/characters/              — create custom character
GET    /api/characters/{id}/         — character details
PUT    /api/characters/{id}/         — update character (own only)
DELETE /api/characters/{id}/         — delete character (own only)

# Podcasts
POST   /api/podcasts/                — create episode
GET    /api/podcasts/                — list my episodes
GET    /api/podcasts/{id}/           — episode details + generation status
GET    /api/podcasts/{id}/status/    — current pipeline stage (polling)
GET    /api/podcasts/{id}/audio/     — download mp3
GET    /api/podcasts/{id}/transcript/— download transcript

# LLM Providers (admin)
GET    /api/providers/               — available providers
```

### Create Episode Request

```json
{
  "topic": "Artificial Intelligence in Education",
  "characters": [1, 3],
  "target_length": "medium",
  "language": "ru",
  "provider": 1
}
```

### Status Polling Response

```json
{
  "id": 42,
  "status": "generating",
  "current_stage": 3,
  "stage_name": "Story Spine",
  "progress": "3/6"
}
```

## Preset Characters

| # | Name | Background | Style | TTS Voice |
|---|------|-----------|-------|-----------|
| 1 | Mark Weber | Serial entrepreneur, 3 failures, 1 success. Lived in 5 countries. | Provocateur, throws out theses, loves numbers and facts | onyx |
| 2 | Lisa Chen | Neurobiologist, left academia for startup. Mother of two. | Analyst, breaks everything apart, but through personal examples | nova |
| 3 | Artyom Volkov | Stand-up comedian, former school teacher. Depression at 30. | Humor as shield, unexpected metaphors, sharp turns | echo |
| 4 | Dina Owens | War journalist, 10 years in conflict zones. Wrote a book. | Storyteller, long narratives, harsh truth | shimmer |
| 5 | Ravi Kumar | Former monk, now tech lead in fintech. Meditates daily. | Philosopher, asks questions instead of answering, long pauses | fable |
| 6 | Sonya Berg | Surgeon, 20 years in ER. Volunteer in crisis zones. | Practitioner, short phrases, "get to the point", emotions on display | alloy |

## Project Structure

```
open_podcast_generator/
├── manage.py
├── config/
│   ├── settings.py
│   ├── urls.py
│   ├── celery.py
│   └── wsgi.py
├── apps/
│   ├── characters/
│   │   ├── models.py
│   │   ├── admin.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── api_views.py
│   │   └── fixtures/
│   │       └── preset_characters.json
│   ├── podcasts/
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── api_views.py
│   │   └── tasks.py
│   ├── generation/
│   │   ├── pipeline.py
│   │   ├── stages/
│   │   │   ├── character_bible.py
│   │   │   ├── conflict_map.py
│   │   │   ├── story_spine.py
│   │   │   ├── dialogue.py
│   │   │   └── quality_gate.py
│   │   ├── prompts/
│   │   │   ├── character_bible.txt
│   │   │   ├── conflict_map.txt
│   │   │   ├── story_spine.txt
│   │   │   ├── dialogue.txt
│   │   │   └── quality_gate.txt
│   │   └── llm_client.py
│   └── tts/
│       ├── synthesizer.py
│       └── audio.py
├── templates/
├── static/
├── media/
└── requirements.txt
```

## Key Dependencies

- Django 5.x
- djangorestframework
- celery + redis
- openai (Python SDK — works with OpenRouter via base_url)
- pydub (audio concatenation)
- psycopg2 (PostgreSQL)

## Design Principles

1. **Characters first, dialogue second** — never generate dialogue without deep character profiles
2. **Every line rooted in experience** — no generic statements, everything traced to a character's backstory
3. **Conflict from different experiences** — natural disagreement, not artificial
4. **Narrative arc** — every episode structured like a story with hook, tension, climax, resolution
5. **Quality over speed** — the Quality Gate can reject and regenerate weak sections
6. **Prompts as files** — easy to iterate without code changes
7. **Single LLM client** — OpenAI-compatible API covers all providers
