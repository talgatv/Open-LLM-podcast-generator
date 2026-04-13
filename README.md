# Open Podcast Generator

> Turn any topic into a scripted, multi-voice podcast episode — end-to-end, from idea to final MP3.

![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Django](https://img.shields.io/badge/django-5.x-092E20)
![DRF](https://img.shields.io/badge/DRF-3.15-red)
![Celery](https://img.shields.io/badge/celery-5.x-37814A)
![OpenAI TTS](https://img.shields.io/badge/TTS-gpt--4o--mini--tts-412991)
![License](https://img.shields.io/badge/license-MIT-green)

Open Podcast Generator takes a topic in plain language and produces a finished, multi-speaker audio episode. Under the hood it runs a six-stage LLM pipeline that writes a per-character "bible", maps the dramatic conflict between speakers, plots a story spine, drafts real dialogue with emotion beats, runs an automated quality gate, and finally synthesizes the result through OpenAI TTS — one voice per character, concatenated into a single MP3.

It ships as a Django + DRF application with a web UI, a REST API, and a Celery worker for async generation. LLM calls are routed through a pluggable provider (OpenRouter by default), so you can point each episode at whichever model gives you the best script.

---

## Features

- **Six-stage LLM pipeline** — Character Bible → Conflict Map → Story Spine → Dialogue → Quality Gate → TTS Synthesis. Each stage is an independent, prompt-driven module under [`apps/generation/stages/`](apps/generation/stages).
- **Automatic quality gate** — An LLM reviewer grades the draft script. If it fails, the pipeline regenerates the dialogue (up to 2 retries) before moving on to audio.
- **Character system** — Characters carry a bio, personality traits, speaking style, emotional triggers, blind spots, and a dedicated OpenAI voice. Ship with presets, add your own, reuse them across episodes.
- **Per-speaker TTS with emotion control** — `gpt-4o-mini-tts` with 10 OpenAI voices. Emotion tags in the script (`excited`, `frustrated`, `thoughtful`, `heated`, …) are translated into voice-direction hints at synthesis time. Segments are concatenated into a single MP3 with `pydub`.
- **Pluggable LLM providers** — `LLMProvider` model lets you switch between OpenRouter, OpenAI, or any OpenAI-compatible endpoint, per-episode.
- **Three surfaces** — server-rendered Web UI, REST API (DRF with router + pagination), and a direct CLI for headless runs.
- **Short / medium / long episode targets** — 3–5 min, 10–15 min, or 20–30 min.
- **Multilingual topics** — topic and output language are per-episode; the default is Russian.
- **Async by default** — Celery worker + Redis broker handle generation off the request cycle; episode status and current stage are persisted for progress polling.

---

## Architecture

```
                 ┌──────────────────────────────────────────────┐
                 │               Django project                 │
                 │                                              │
   Browser ─────▶│  Web UI  ── episode_create / episode_detail  │
                 │                                              │
   curl / SDK ──▶│  REST API  ── /api/podcasts/  /api/characters │
                 │        │                                     │
                 │        ▼                                     │
                 │   Episode (DB)  ◀──── characters M2M         │
                 │        │                                     │
                 └────────┼─────────────────────────────────────┘
                          │  delay()
                          ▼
                 ┌──────────────────────────────────────────────┐
                 │  Celery worker (Redis broker)                │
                 │  apps/podcasts/tasks.py                      │
                 │        │                                     │
                 │        ▼                                     │
                 │  apps/generation/pipeline.run_pipeline()     │
                 │        │                                     │
                 │        ├─▶ 1. Character Bible   ┐            │
                 │        ├─▶ 2. Conflict Map      │  LLM       │
                 │        ├─▶ 3. Story Spine       │ (OpenRouter│
                 │        ├─▶ 4. Dialogue          │ / OpenAI)  │
                 │        ├─▶ 5. Quality Gate      ┘            │
                 │        │                                     │
                 │        └─▶ 6. TTS Synthesis ──▶ OpenAI TTS   │
                 │                       │                      │
                 │                       ▼                      │
                 │           media/podcasts/audio/<ep>.mp3      │
                 └──────────────────────────────────────────────┘
```

---

## The six-stage pipeline

| # | Stage          | Module                                     | Purpose                                                                                          |
|---|----------------|--------------------------------------------|--------------------------------------------------------------------------------------------------|
| 1 | Character Bible | `apps/generation/stages/character_bible.py` | Expand each character into a topic-specific "bible": what they know, feel, and care about here. |
| 2 | Conflict Map    | `apps/generation/stages/conflict_map.py`    | Identify the dramatic tension points between characters on this topic.                           |
| 3 | Story Spine     | `apps/generation/stages/story_spine.py`     | Build a narrative arc (beats + episode title) from bibles and conflict map.                      |
| 4 | Dialogue        | `apps/generation/stages/dialogue.py`        | Draft the actual speaker-by-speaker script with emotion beats and stage directions.              |
| 5 | Quality Gate    | `apps/generation/stages/quality_gate.py`    | LLM-reviewed pass/fail check; failing drafts are regenerated (up to 2 retries).                  |
| 6 | TTS Synthesis   | `apps/tts/synthesizer.py` + `audio.py`      | Per-line OpenAI TTS with emotion-driven instructions, concatenated into a single MP3.            |

Orchestration lives in [`apps/generation/pipeline.py`](apps/generation/pipeline.py). The `Episode` model persists intermediate artifacts (`character_bibles`, `conflict_map`, `story_spine`, `script`, `transcript`) as JSON fields, so you can inspect every stage after the fact.

---

## Tech stack

- **Python 3.11+**
- **Django 5** + **Django REST Framework** — web UI, models, and the public API
- **Celery 5** + **Redis** — async episode generation
- **OpenAI SDK** — `gpt-4o-mini-tts` for audio, optionally for LLM too
- **OpenRouter** — default LLM provider (OpenAI-compatible)
- **pydub** — audio segment concatenation
- **SQLite** (default) or **PostgreSQL** (`psycopg2-binary` is already in `requirements.txt`)

---

## Project layout

```
open_podcast_generator/
├── apps/
│   ├── characters/          # Character model, serializers, API, fixtures
│   │   └── fixtures/preset_characters.json
│   ├── podcasts/            # Episode & LLMProvider models, API, Celery tasks
│   │   ├── api_views.py
│   │   ├── tasks.py         # Celery entrypoint
│   │   └── views.py         # Web UI views
│   ├── generation/
│   │   ├── pipeline.py      # Orchestrates the six stages
│   │   ├── llm_client.py    # LLM provider abstraction
│   │   ├── prompts/         # Prompt templates (.txt)
│   │   └── stages/          # One module per pipeline stage
│   └── tts/
│       ├── synthesizer.py   # OpenAI gpt-4o-mini-tts bindings
│       └── audio.py         # pydub-based segment concatenation
├── config/                  # Django settings, URLs, WSGI, Celery app
├── templates/               # Server-rendered Web UI
├── static/                  # CSS
├── media/podcasts/audio/    # Generated episode MP3s (gitignored)
├── manage.py
├── test_podcast.py          # Headless pipeline runner (no Celery required)
├── requirements.txt
├── .env.example
└── README.md
```

---

## Quick start

```bash
# 1. Clone & enter the project
git clone <your-remote> open_podcast_generator
cd open_podcast_generator

# 2. Python environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Configuration
cp .env.example .env
# then edit .env and paste your real OpenRouter + OpenAI keys

# 4. Database + preset characters
python manage.py migrate
python manage.py loaddata apps/characters/fixtures/preset_characters.json

# 5. Start Redis (required for Celery)
#    Option A — system: redis-server
#    Option B — Docker: docker run --rm -p 6379:6379 redis:7-alpine

# 6. Start the Celery worker (new shell, env activated)
celery -A config worker -l info

# 7. Start the Django dev server (another shell)
python manage.py runserver
```

Open <http://localhost:8000/> and you're in.

> Before anything generates, you need at least one `LLMProvider` row in the database.
> Create it via the Django admin (`/admin/`) — set `name`, `api_base_url` (e.g.
> `https://openrouter.ai/api/v1`), `api_key`, `model_name`, and flag it `is_default`.

---

## Generating your first episode

**Web UI**
1. Visit <http://localhost:8000/characters/> and confirm at least two characters exist.
2. Go to <http://localhost:8000/create/>, pick two characters, type a topic, choose a length, submit.
3. You'll land on the episode detail page — it polls for progress through the six stages.
4. When status flips to `completed`, the MP3 is at `/episode/<id>/audio/`.

**CLI (no Celery needed)**
```bash
python test_podcast.py "The ethics of AI companions" short ru
```
Arguments: `topic`, `length` (`short|medium|long`), `language`. Runs the pipeline synchronously against the default `LLMProvider` and writes the MP3 under `media/podcasts/audio/`.

**REST API**
```bash
# Create a new episode (it'll be queued for Celery)
curl -X POST http://localhost:8000/api/podcasts/ \
  -H "Content-Type: application/json" \
  -d '{
        "topic": "Why everyone is suddenly into mechanical keyboards",
        "target_length": "short",
        "language": "en",
        "character_ids": [1, 2]
      }'

# Poll status
curl http://localhost:8000/api/podcasts/<id>/
```

---

## REST API reference

All endpoints are mounted under `/api/` and use DRF's default router (pagination: `PAGE_SIZE=20`).

| Method | Endpoint                    | Purpose                                                |
|--------|-----------------------------|--------------------------------------------------------|
| GET    | `/api/characters/`          | List characters (presets + custom)                     |
| POST   | `/api/characters/`          | Create a custom character                              |
| GET    | `/api/characters/{id}/`     | Retrieve one                                           |
| PATCH  | `/api/characters/{id}/`     | Update                                                 |
| DELETE | `/api/characters/{id}/`     | Delete                                                 |
| GET    | `/api/podcasts/`            | List episodes                                          |
| POST   | `/api/podcasts/`            | Create an episode and enqueue generation               |
| GET    | `/api/podcasts/{id}/`       | Retrieve episode (includes `status`, `current_stage`)  |
| DELETE | `/api/podcasts/{id}/`       | Delete an episode                                      |
| GET    | `/api/providers/`           | List LLM providers                                     |
| POST   | `/api/providers/`           | Register a new LLM provider                            |

Web UI routes: `/`, `/create/`, `/episode/<id>/`, `/episode/<id>/audio/`, `/characters/`, `/admin/`.

---

## Configuration

All settings are read from environment variables via `python-dotenv` in `config/settings.py`.

| Variable                 | Required | Description                                                       |
|--------------------------|----------|-------------------------------------------------------------------|
| `openrouter`             | yes      | OpenRouter API key (used by the LLM pipeline)                     |
| `openai`                 | yes      | OpenAI API key (TTS synthesis; optionally LLM)                    |
| `DJANGO_SECRET_KEY`      | prod     | Django secret key. A dev default is used when unset.              |
| `DJANGO_DEBUG`           | no       | `True`/`False`. Defaults to `True` in `settings.py`.              |
| `CELERY_BROKER_URL`      | no       | Defaults to `redis://localhost:6379/0`                            |
| `CELERY_RESULT_BACKEND`  | no       | Defaults to `redis://localhost:6379/0`                            |

> ℹ️ The lowercase variable names (`openrouter`, `openai`) are intentional — they match what
> `config/settings.py` reads. Keep them lowercase in your `.env`.

---

## Characters and voices

A character is a reusable speaker profile with:

- `bio`, `background`, `speaking_style`
- `personality_traits` (JSON list)
- `emotional_triggers` — what sets them off
- `blind_spots` — biases and limitations
- `tts_voice` — one of OpenAI's 10 voices: `alloy`, `ash`, `ballad`, `coral`, `echo`, `fable`, `nova`, `onyx`, `sage`, `shimmer`
- `is_preset` — preset characters are shipped via fixtures and visible to everyone

Each line in the generated script carries an `emotion` tag. At synthesis time these get turned into voice-direction hints (`"Speak with energy and enthusiasm."`, `"Speak slowly and reflectively."`, …) and passed to `gpt-4o-mini-tts` as `instructions`. See [`apps/tts/synthesizer.py`](apps/tts/synthesizer.py) for the full mapping.

---

## Cost and model notes

This project calls two paid APIs: **OpenRouter** (LLM, five stages) and **OpenAI** (TTS, one stage). You own every call. Costs scale with:

- Episode length (`short` / `medium` / `long`) — affects token usage across all LLM stages and total seconds of TTS.
- Quality Gate retries — up to 2 extra dialogue regenerations per episode.
- Model choice — picked per-episode via `LLMProvider.model_name`.

Keep an eye on your dashboards, especially while iterating on prompts.

---

## Development tips

- **Iterate without Celery** — use `python test_podcast.py "…"` to run the pipeline synchronously and print a transcript preview. Much faster feedback loop than clicking through the UI.
- **Inspect intermediate artifacts** — every stage writes back to the `Episode` row (`character_bibles`, `conflict_map`, `story_spine`, `script`). Open the record in Django admin to see exactly what the LLM produced.
- **Tune prompts** — prompts live as plain `.txt` files under `apps/generation/prompts/`. Edit, rerun `test_podcast.py`, compare.
- **Add a character** — either create it via the Web UI / API, or add it to `apps/characters/fixtures/preset_characters.json` with `is_preset: true`.

---

## Roadmap

- ElevenLabs and local XTTS backends alongside OpenAI TTS
- RSS feed export so a generated library becomes a subscribable podcast
- Per-character voice cloning
- Scheduled generation (cron → Celery beat → new episode per day)
- Richer quality gate with explicit rubric scores instead of pass/fail

---

## License

Released under the [MIT License](LICENSE). Copyright holder placeholder is set in `LICENSE` — update it with your name before publishing.

---

## Acknowledgements

- [OpenRouter](https://openrouter.ai/) — LLM routing
- [OpenAI](https://platform.openai.com/) — `gpt-4o-mini-tts`
- [Django](https://www.djangoproject.com/) & [DRF](https://www.django-rest-framework.org/)
- [Celery](https://docs.celeryq.dev/) — async workers
- [pydub](https://github.com/jiaaro/pydub) — audio handling
