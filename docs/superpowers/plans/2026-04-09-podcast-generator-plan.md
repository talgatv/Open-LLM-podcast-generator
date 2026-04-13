# Open Podcast Generator — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> **NOTE:** No git operations in this project. Skip all commit steps. Just write code.

**Goal:** Build a Django service that generates engaging character-driven podcasts via a multi-stage LLM pipeline with OpenAI TTS audio synthesis.

**Architecture:** Django monolith with Celery for async pipeline processing. Two entry points (Web UI + REST API). Generation pipeline: Character Bible → Conflict Map → Story Spine → Dialogue → Quality Gate → TTS Synthesis.

**Tech Stack:** Python 3.10, Django 5.x, Celery, Redis, PostgreSQL, OpenAI SDK (via OpenRouter), pydub, DRF, HTMX

---

## File Map

```
open_podcast_generator/
├── manage.py
├── requirements.txt
├── .env                              # Already exists — OpenRouter key
├── config/
│   ├── __init__.py
│   ├── settings.py                   # Django settings with Celery, DRF config
│   ├── urls.py                       # Root URL config
│   ├── celery.py                     # Celery app setup
│   └── wsgi.py
├── apps/
│   ├── __init__.py
│   ├── characters/
│   │   ├── __init__.py
│   │   ├── models.py                 # Character model
│   │   ├── admin.py                  # Admin for preset characters
│   │   ├── serializers.py            # DRF serializers
│   │   ├── api_views.py              # DRF viewsets
│   │   ├── urls.py                   # App URL config
│   │   └── fixtures/
│   │       └── preset_characters.json # 6 preset characters
│   ├── podcasts/
│   │   ├── __init__.py
│   │   ├── models.py                 # Episode, LLMProvider models
│   │   ├── admin.py                  # Admin for episodes, providers
│   │   ├── serializers.py            # DRF serializers
│   │   ├── api_views.py              # DRF viewsets
│   │   ├── urls.py                   # App URL config
│   │   └── tasks.py                  # Celery tasks — pipeline orchestration
│   ├── generation/
│   │   ├── __init__.py
│   │   ├── llm_client.py             # Unified OpenAI-compatible LLM client
│   │   ├── pipeline.py               # Celery chain orchestration
│   │   ├── stages/
│   │   │   ├── __init__.py
│   │   │   ├── character_bible.py    # Stage 1
│   │   │   ├── conflict_map.py       # Stage 2
│   │   │   ├── story_spine.py        # Stage 3
│   │   │   ├── dialogue.py           # Stage 4
│   │   │   └── quality_gate.py       # Stage 5
│   │   └── prompts/
│   │       ├── character_bible.txt
│   │       ├── conflict_map.txt
│   │       ├── story_spine.txt
│   │       ├── dialogue.txt
│   │       └── quality_gate.txt
│   └── tts/
│       ├── __init__.py
│       ├── synthesizer.py            # OpenAI TTS calls
│       └── audio.py                  # Audio concatenation (pydub)
├── templates/
│   ├── base.html
│   ├── characters/
│   │   └── character_list.html
│   └── podcasts/
│       ├── episode_create.html
│       ├── episode_list.html
│       └── episode_detail.html
├── static/
│   └── css/
│       └── style.css
└── media/                            # Generated audio + transcripts
    └── podcasts/
```

---

### Task 1: Project Scaffold & Dependencies

**Files:**
- Create: `requirements.txt`
- Create: `manage.py`
- Create: `config/__init__.py`, `config/settings.py`, `config/urls.py`, `config/celery.py`, `config/wsgi.py`
- Create: `apps/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```
Django>=5.0,<6.0
djangorestframework>=3.15
celery[redis]>=5.4
redis>=5.0
openai>=1.30
pydub>=0.25
psycopg2-binary>=2.9
python-dotenv>=1.0
django-cors-headers>=4.3
```

- [ ] **Step 2: Install dependencies**

Run: `cd /home/denim/Projects/open_podcast_generator && pip install -r requirements.txt`
Expected: All packages install successfully

- [ ] **Step 3: Create Django project config**

`config/__init__.py`:
```python
from .celery import app as celery_app

__all__ = ("celery_app",)
```

`config/celery.py`:
```python
import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("open_podcast_generator")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
```

`config/settings.py`:
```python
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "dev-secret-key-change-in-production")
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "corsheaders",
    "apps.characters",
    "apps.podcasts",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = []
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Celery
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"

# DRF
REST_FRAMEWORK = {
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
}

# OpenRouter / LLM
OPENROUTER_API_KEY = os.getenv("openrouter", "")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

# OpenAI TTS
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
```

Note: We start with SQLite for dev simplicity. PostgreSQL can be swapped in settings later.

`config/urls.py`:
```python
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("apps.characters.urls")),
    path("api/", include("apps.podcasts.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

`config/wsgi.py`:
```python
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
```

- [ ] **Step 4: Create manage.py**

```python
#!/usr/bin/env python
import os
import sys

def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)

if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Create apps/__init__.py**

Empty file.

- [ ] **Step 6: Verify Django starts**

Run: `cd /home/denim/Projects/open_podcast_generator && python manage.py check`
Expected: `System check identified no issues.`

---

### Task 2: Characters App — Model & Admin

**Files:**
- Create: `apps/characters/__init__.py`, `apps/characters/models.py`, `apps/characters/admin.py`

- [ ] **Step 1: Create Character model**

`apps/characters/__init__.py`: empty file

`apps/characters/models.py`:
```python
from django.conf import settings
from django.db import models


class Character(models.Model):
    TTS_VOICE_CHOICES = [
        ("alloy", "Alloy"),
        ("echo", "Echo"),
        ("fable", "Fable"),
        ("nova", "Nova"),
        ("onyx", "Onyx"),
        ("shimmer", "Shimmer"),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    bio = models.TextField(help_text="Short biography")
    background = models.TextField(help_text="Life experience, profession, key events")
    personality_traits = models.JSONField(
        default=list, help_text='List of traits, e.g. ["ironic", "direct"]'
    )
    speaking_style = models.TextField(
        help_text="Speech patterns description"
    )
    emotional_triggers = models.TextField(
        help_text="What emotionally sets them off"
    )
    blind_spots = models.TextField(
        help_text="Biases and blind spots"
    )
    tts_voice = models.CharField(
        max_length=10, choices=TTS_VOICE_CHOICES, default="alloy"
    )
    is_preset = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="characters",
    )
    language = models.CharField(max_length=10, default="en")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ["-is_preset", "name"]
```

- [ ] **Step 2: Create Character admin**

`apps/characters/admin.py`:
```python
from django.contrib import admin
from .models import Character


@admin.register(Character)
class CharacterAdmin(admin.ModelAdmin):
    list_display = ["name", "tts_voice", "is_preset", "language"]
    list_filter = ["is_preset", "tts_voice", "language"]
    search_fields = ["name", "bio"]
    prepopulated_fields = {"slug": ("name",)}
```

- [ ] **Step 3: Run migrations**

Run: `cd /home/denim/Projects/open_podcast_generator && python manage.py makemigrations characters && python manage.py migrate`
Expected: Migration created and applied successfully

---

### Task 3: Podcasts App — Models (Episode + LLMProvider)

**Files:**
- Create: `apps/podcasts/__init__.py`, `apps/podcasts/models.py`, `apps/podcasts/admin.py`

- [ ] **Step 1: Create Episode and LLMProvider models**

`apps/podcasts/__init__.py`: empty file

`apps/podcasts/models.py`:
```python
from django.conf import settings
from django.db import models


class LLMProvider(models.Model):
    name = models.CharField(max_length=200)
    api_base_url = models.URLField()
    api_key = models.CharField(max_length=500)
    model_name = models.CharField(max_length=200)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} ({self.model_name})"

    class Meta:
        ordering = ["-is_default", "name"]

    def save(self, *args, **kwargs):
        if self.is_default:
            LLMProvider.objects.filter(is_default=True).exclude(pk=self.pk).update(
                is_default=False
            )
        super().save(*args, **kwargs)


class Episode(models.Model):
    LENGTH_CHOICES = [
        ("short", "Short (3-5 min)"),
        ("medium", "Medium (10-15 min)"),
        ("long", "Long (20-30 min)"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("generating", "Generating"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]
    STAGE_NAMES = {
        1: "Character Bible",
        2: "Conflict Map",
        3: "Story Spine",
        4: "Dialogue",
        5: "Quality Gate",
        6: "TTS Synthesis",
    }

    title = models.CharField(max_length=500, blank=True)
    topic = models.TextField()
    language = models.CharField(max_length=10, default="ru")
    target_length = models.CharField(max_length=10, choices=LENGTH_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    current_stage = models.IntegerField(default=0)
    characters = models.ManyToManyField(
        "characters.Character", related_name="episodes"
    )
    character_bibles = models.JSONField(default=dict, blank=True)
    conflict_map = models.JSONField(default=dict, blank=True)
    story_spine = models.JSONField(default=dict, blank=True)
    script = models.JSONField(default=list, blank=True)
    transcript = models.TextField(blank=True)
    audio_file = models.FileField(upload_to="podcasts/audio/", blank=True)
    error_message = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="episodes",
    )
    llm_provider = models.ForeignKey(
        LLMProvider,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title or f"Episode on: {self.topic[:50]}"

    @property
    def stage_name(self):
        return self.STAGE_NAMES.get(self.current_stage, "Waiting")

    @property
    def progress(self):
        if self.current_stage == 0:
            return "0/6"
        return f"{self.current_stage}/6"

    class Meta:
        ordering = ["-created_at"]
```

- [ ] **Step 2: Create admin**

`apps/podcasts/admin.py`:
```python
from django.contrib import admin
from .models import Episode, LLMProvider


@admin.register(LLMProvider)
class LLMProviderAdmin(admin.ModelAdmin):
    list_display = ["name", "model_name", "is_default"]
    list_filter = ["is_default"]


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ["title", "topic", "status", "current_stage", "target_length", "created_at"]
    list_filter = ["status", "target_length", "language"]
    search_fields = ["title", "topic"]
    readonly_fields = [
        "character_bibles", "conflict_map", "story_spine",
        "script", "transcript", "audio_file",
        "current_stage", "status", "error_message",
    ]
```

- [ ] **Step 3: Run migrations**

Run: `cd /home/denim/Projects/open_podcast_generator && python manage.py makemigrations podcasts && python manage.py migrate`
Expected: Migration created and applied successfully

---

### Task 4: Preset Characters Fixture

**Files:**
- Create: `apps/characters/fixtures/preset_characters.json`

- [ ] **Step 1: Create fixture with 6 preset characters**

`apps/characters/fixtures/preset_characters.json`:
```json
[
  {
    "model": "characters.character",
    "pk": 1,
    "fields": {
      "name": "Mark Weber",
      "slug": "mark-weber",
      "bio": "Serial entrepreneur who built and lost three companies before his fourth became a $100M exit. Lived in Berlin, Singapore, São Paulo, NYC, and Lagos.",
      "background": "Started his first company at 19 selling refurbished laptops. First bankruptcy at 23 — lost his apartment. Built a logistics startup in Singapore that scaled to 200 employees before a co-founder dispute killed it. Third attempt was a fintech in Brazil that regulators shut down. Finally built a developer tools company in NYC that got acquired. Now angel invests from Lagos. Has seen every way a company can die.",
      "personality_traits": ["provocative", "data-driven", "impatient", "brutally honest", "competitive"],
      "speaking_style": "Throws out bold claims backed by numbers. Interrupts when he disagrees. Uses business war stories as ammunition. Speaks fast, likes to challenge assumptions. Often starts with 'Here is what nobody tells you...'",
      "emotional_triggers": "People who romanticize entrepreneurship without understanding the cost. Theoretical advice from people who never built anything. When someone says 'it is not about the money.'",
      "blind_spots": "Sees everything through a business lens. Struggles to value things that cannot be measured. Sometimes dismisses emotional arguments as weakness. Survivorship bias — thinks his path is replicable.",
      "tts_voice": "onyx",
      "is_preset": true,
      "created_by": null,
      "language": "en"
    }
  },
  {
    "model": "characters.character",
    "pk": 2,
    "fields": {
      "name": "Lisa Chen",
      "slug": "lisa-chen",
      "bio": "Former neurobiology researcher at MIT who left academia to co-found a brain-computer interface startup. Mother of two kids under five.",
      "background": "Spent 8 years in a neurobiology lab studying decision-making under stress. Published 23 papers, got tenure track — and quit. The trigger: watching her PhD students burn out while university bureaucracy moved at glacial pace. Co-founded a BCI startup that is trying to help stroke patients regain motor control. Juggles investor calls with school pickup. Her husband is a stay-at-home dad, which she gets judged for constantly.",
      "personality_traits": ["analytical", "empathetic", "perfectionist", "quietly fierce", "self-doubting"],
      "speaking_style": "Breaks complex ideas into simple parts using personal examples. Says 'the research actually shows...' but then immediately connects it to a real story. Pauses to think before answering. Sometimes catches herself being too academic and course-corrects with humor.",
      "emotional_triggers": "When people dismiss science they do not understand. The guilt of choosing startup over more time with her kids. Being talked over in meetings because she is the only woman.",
      "blind_spots": "Over-relies on data — sometimes the data does not exist yet and you have to go with gut. Can be paralyzed by wanting to be thorough when speed matters. Tends to see academia-style rigor as the gold standard for all decisions.",
      "tts_voice": "nova",
      "is_preset": true,
      "created_by": null,
      "language": "en"
    }
  },
  {
    "model": "characters.character",
    "pk": 3,
    "fields": {
      "name": "Artyom Volkov",
      "slug": "artyom-volkov",
      "bio": "Stand-up comedian who used to be a high school math teacher. Went through severe depression at 30, came out the other side doing comedy about it.",
      "background": "Taught math in a rough Moscow suburb for 7 years. Loved the kids, hated the system. Started doing open mics to cope with burnout. Got fired after a video of his set about the education system went viral — administration did not appreciate the jokes. Depression hit hard: 6 months barely leaving his apartment. Therapy and comedy pulled him out. Now tours Russia and Europe. His comedy is dark, honest, and unexpectedly deep. Still tutors kids for free on weekends.",
      "personality_traits": ["witty", "self-deprecating", "observant", "emotionally raw", "deflects with humor"],
      "speaking_style": "Uses humor as a way to approach heavy topics. Unexpected metaphors — compares politics to classroom dynamics, tech to teenage relationships. Gets suddenly serious mid-joke. Interrupts himself with 'sorry, but that reminds me of...' Stories from teaching days are his secret weapon.",
      "emotional_triggers": "Adults who gave up on difficult kids. People who treat mental health as weakness. When comedy is dismissed as not serious. Bureaucratic cruelty.",
      "blind_spots": "Uses humor to avoid genuine vulnerability sometimes. Can be dismissive of corporate/business world he does not understand. Romanticizes struggle. Sometimes his jokes land too hard and he does not notice he has hurt someone.",
      "tts_voice": "echo",
      "is_preset": true,
      "created_by": null,
      "language": "en"
    }
  },
  {
    "model": "characters.character",
    "pk": 4,
    "fields": {
      "name": "Dina Owens",
      "slug": "dina-owens",
      "bio": "War correspondent who spent 10 years in conflict zones across Middle East, Africa, and Eastern Europe. Wrote a bestselling memoir about it.",
      "background": "First assignment was Iraq at 24. Was kidnapped in Syria for 11 days — the experience that defined her career and broke her first marriage. Covered the refugee crisis from inside the camps, not from hotel lobbies. Won two press freedom awards. Her memoir 'The Weight of Witness' became a bestseller. Left field journalism at 38 after a close call in Ukraine. Now teaches at Columbia and does long-form investigative pieces. Has PTSD that she manages, not hides.",
      "personality_traits": ["fearless", "blunt", "deeply compassionate", "impatient with superficiality", "haunted"],
      "speaking_style": "Storyteller — every point comes wrapped in a vivid scene. Does not sugarcoat. Long, gripping narratives that land like punches. Quiet voice that forces you to lean in. When she disagrees, she does not argue — she tells you a story that makes your position feel naive.",
      "emotional_triggers": "People who talk about war zones they have never been to. Performative empathy. When someone says 'I understand' about trauma they have not experienced. Governments lying about civilian casualties.",
      "blind_spots": "Can be elitist about whose opinion 'counts' — values lived experience so much she sometimes dismisses valid outside perspectives. Her intensity can shut people down. Struggles to engage with 'small' problems after seeing extreme suffering.",
      "tts_voice": "shimmer",
      "is_preset": true,
      "created_by": null,
      "language": "en"
    }
  },
  {
    "model": "characters.character",
    "pk": 5,
    "fields": {
      "name": "Ravi Kumar",
      "slug": "ravi-kumar",
      "bio": "Former Buddhist monk who spent 5 years in a monastery in Thailand, then became a tech lead at a fintech startup in London. Meditates for an hour every morning.",
      "background": "Grew up in Bangalore in a tech family. Got a CS degree, worked at Google for 2 years, had a breakdown at 25 — the classic 'is this all there is?' moment. Flew to Thailand, walked into a monastery, stayed 5 years. Learned Pali, taught meditation to tourists, lived without a phone. Came back because his father got sick. Re-entered tech but with completely different eyes. Now leads a team of 15 at a payments startup. His team has the lowest turnover in the company because he actually listens. Still has not figured out if he belongs in tech or in a monastery.",
      "personality_traits": ["contemplative", "patient", "unexpectedly funny", "deeply curious", "torn between worlds"],
      "speaking_style": "Asks questions instead of making statements. Long pauses that make people uncomfortable — but the thing he says after is always worth the wait. Uses analogies from monastery life to explain tech problems and vice versa. Gentle but will not back down from a point he believes in. Sometimes starts a sentence with 'In the monastery, we had a word for this...'",
      "emotional_triggers": "The tech industry treating people as resources. Hustle culture glorifying burnout. When someone is clearly suffering but pretending they are fine. Shallow mindfulness apps that commodify meditation.",
      "blind_spots": "Can be too patient when urgency is needed. Sometimes his philosophical framing feels condescending even when he does not mean it. Idealizes monastery life — forgets it had politics too. Struggles with the ethical compromises fintech requires.",
      "tts_voice": "fable",
      "is_preset": true,
      "created_by": null,
      "language": "en"
    }
  },
  {
    "model": "characters.character",
    "pk": 6,
    "fields": {
      "name": "Sonya Berg",
      "slug": "sonya-berg",
      "bio": "Trauma surgeon with 20 years in emergency medicine. Volunteers with Doctors Without Borders. Known for being brutally direct and impossibly kind.",
      "background": "Started as an ER nurse at 21, went to med school at 28 while working night shifts. First surgery rotation, she saved a teenager from a car crash — the mother's hug afterward is what she still thinks about on bad days. Did 4 missions with MSF in South Sudan, Haiti, and Yemen. Lost a patient she should not have lost during her second MSF mission — still carries it. Her marriage survived 20 years of her being on-call. Two grown kids who became a teacher and a social worker. She says that means she did something right.",
      "personality_traits": ["direct", "warm underneath", "action-oriented", "dark humor", "emotionally resilient"],
      "speaking_style": "Short, punchy sentences. Gets to the point fast — 'in the ER you have 30 seconds, not 30 minutes.' Dark humor about medical situations. When she cares deeply, her sentences get longer and softer. Interrupts long-winded explanations with 'okay but what are we actually doing about it?'",
      "emotional_triggers": "Preventable deaths caused by bureaucracy or politics. People who complain about small problems in front of real suffering. Anti-science movements. When someone in power does not take responsibility.",
      "blind_spots": "Impatient with process and deliberation — her 'just do it' attitude does not always work outside the ER. Can accidentally minimize others' pain because she has seen worse. Her directness reads as coldness to people who do not know her. Struggles with slowness of systemic change.",
      "tts_voice": "alloy",
      "is_preset": true,
      "created_by": null,
      "language": "en"
    }
  }
]
```

- [ ] **Step 2: Load fixtures**

Run: `cd /home/denim/Projects/open_podcast_generator && python manage.py loaddata preset_characters`
Expected: `Installed 6 object(s) from 1 fixture(s)`

---

### Task 5: LLM Client

**Files:**
- Create: `apps/generation/__init__.py`, `apps/generation/llm_client.py`

- [ ] **Step 1: Create unified LLM client**

`apps/generation/__init__.py`: empty file

`apps/generation/llm_client.py`:
```python
from openai import OpenAI
from django.conf import settings


def get_llm_client(provider=None):
    """Return an OpenAI-compatible client configured for the given provider."""
    if provider:
        return OpenAI(
            api_key=provider.api_key,
            base_url=provider.api_base_url,
        )
    return OpenAI(
        api_key=settings.OPENROUTER_API_KEY,
        base_url=settings.OPENROUTER_BASE_URL,
    )


def llm_chat(messages, provider=None, model=None, temperature=0.8, max_tokens=4096):
    """Send a chat completion request and return the response text."""
    client = get_llm_client(provider)
    model_name = model or (provider.model_name if provider else "openai/gpt-4o")

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content


def llm_chat_json(messages, provider=None, model=None, temperature=0.7, max_tokens=4096):
    """Send a chat completion request expecting JSON response."""
    client = get_llm_client(provider)
    model_name = model or (provider.model_name if provider else "openai/gpt-4o")

    response = client.chat.completions.create(
        model=model_name,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content
```

- [ ] **Step 2: Verify import works**

Run: `cd /home/denim/Projects/open_podcast_generator && python -c "from apps.generation.llm_client import llm_chat, llm_chat_json; print('OK')"`
Expected: `OK`

---

### Task 6: Generation Prompts

**Files:**
- Create: `apps/generation/prompts/character_bible.txt`
- Create: `apps/generation/prompts/conflict_map.txt`
- Create: `apps/generation/prompts/story_spine.txt`
- Create: `apps/generation/prompts/dialogue.txt`
- Create: `apps/generation/prompts/quality_gate.txt`

- [ ] **Step 1: Create character_bible.txt**

```
You are a character developer for a podcast production studio. Your job is to take a character profile and a podcast topic, and create a rich "character bible" — a deep profile of how THIS character relates to THIS topic through their lived experience.

TOPIC: {topic}
LANGUAGE: {language}
CHARACTER NAME: {name}
CHARACTER BIO: {bio}
CHARACTER BACKGROUND: {background}
CHARACTER PERSONALITY: {personality_traits}
CHARACTER SPEAKING STYLE: {speaking_style}
CHARACTER EMOTIONAL TRIGGERS: {emotional_triggers}
CHARACTER BLIND SPOTS: {blind_spots}

Generate a character bible with the following sections. Write in {language}.

1. **Personal Stories** (3-5 stories): Specific, vivid life experiences this character has that connect to the topic. Each story should have:
   - A concrete setting (time, place, sensory details)
   - An emotional core (what they felt, what it cost them)
   - A lesson or scar it left
   - These must NOT be generic. Not "I once worked in tech" but "It was 3am in the server room in Singapore when I realized the entire database was gone and my co-founder was not answering his phone"

2. **Emotional Stakes**: What does this character personally have at stake in this topic? Why do they CARE, not just have opinions?

3. **Hot Takes**: 2-3 strong, specific opinions this character holds about the topic that come from their experience. These should be the kind of opinions that would make someone else in the room say "wait, what?"

4. **Vulnerable Points**: 1-2 areas where this character is privately uncertain or conflicted about the topic. Things they would not admit easily but might come out in an intense conversation.

5. **Conversation Weapons**: What stories or arguments will this character deploy when challenged? What is their rhetorical style when they feel attacked?

Respond in JSON format:
{{
  "character_name": "{name}",
  "personal_stories": [
    {{"title": "...", "setting": "...", "story": "...", "emotional_core": "...", "lesson": "..."}}
  ],
  "emotional_stakes": "...",
  "hot_takes": ["...", "..."],
  "vulnerable_points": ["...", "..."],
  "conversation_weapons": "..."
}}
```

- [ ] **Step 2: Create conflict_map.txt**

```
You are a podcast story architect. You have character bibles for {num_characters} podcast hosts who will discuss the topic "{topic}". Your job is to find the natural conflicts, tensions, and surprising connections between them.

CHARACTER BIBLES:
{character_bibles_json}

Analyze the character bibles and produce a conflict map. Write analysis in {language}.

For EACH pair of characters, identify:

1. **Core Tension**: Where their life experiences lead them to fundamentally different conclusions about the topic. This should feel inevitable given who they are, not manufactured.

2. **Shock Points**: Which specific story from Character A would genuinely surprise or provoke Character B? What would make them say "wait, that changes things"?

3. **Common Ground They Will Discover**: Where do they actually agree but approach from such different angles that they will not realize it until deep in the conversation?

4. **The Moment**: What is the single most dramatic exchange these two could have? The moment where their different worlds collide and create something neither expected?

5. **Intensity Rating**: 1-10, how heated will this pairing get?

Respond in JSON format:
{{
  "pairs": [
    {{
      "character_a": "...",
      "character_b": "...",
      "core_tension": "...",
      "shock_points": [{{"from": "A", "story": "...", "impact_on": "B", "why_it_shocks": "..."}}],
      "common_ground": "...",
      "the_moment": "...",
      "intensity": 8
    }}
  ],
  "overall_dynamic": "...",
  "recommended_conversation_order": "..."
}}
```

- [ ] **Step 3: Create story_spine.txt**

```
You are a podcast episode director. Think like a screenwriter — you are building a narrative arc that will keep listeners hooked from the first second to the last.

TOPIC: {topic}
LANGUAGE: {language}
TARGET LENGTH: {target_length}
CHARACTER BIBLES: {character_bibles_json}
CONFLICT MAP: {conflict_map_json}

Target word count for the dialogue based on length:
- short: 800-1200 words
- medium: 2500-3500 words
- long: 5500-7500 words

Build a beat sheet — an ordered sequence of story beats. Each beat is a moment in the conversation.

Structure requirements:
1. **HOOK** (first beat): Must grab attention in the first 10 seconds. A provocative claim, a shocking personal story, or a question that makes you lean in. NOT a generic introduction.
2. **RISING TENSION** (2-4 beats): Each beat escalates. Characters reveal more, disagree more, get more personal. Use the conflict map — detonate tension points in order of intensity.
3. **CLIMAX** (1-2 beats): The peak moment. The biggest conflict explodes, or someone reveals something vulnerable that changes the conversation. This is "the moment" from the conflict map.
4. **RESOLUTION** (1-2 beats): Not a neat bow. Characters find unexpected common ground, or agree to disagree with genuine respect. Someone says something that reframes the entire conversation.

For each beat specify:
- Which character drives it
- What happens emotionally (not just topically)
- What specific story or argument they use (from the character bible)
- How other characters react

Respond in JSON format:
{{
  "title": "...",
  "beats": [
    {{
      "number": 1,
      "phase": "hook|rising|climax|resolution",
      "driver": "character name",
      "action": "what happens in this beat",
      "story_used": "which personal story from bible, or null",
      "emotional_shift": "what changes emotionally",
      "other_reactions": {{"character_name": "how they react"}},
      "target_words": 200
    }}
  ],
  "total_target_words": 3000
}}
```

- [ ] **Step 4: Create dialogue.txt**

```
You are a podcast dialogue writer. You write dialogue that sounds like real people talking — not essays read aloud.

TOPIC: {topic}
LANGUAGE: {language}
CHARACTER BIBLES: {character_bibles_json}
STORY SPINE (BEAT SHEET): {story_spine_json}

Write the full podcast dialogue following the beat sheet exactly.

CRITICAL RULES:
1. **Every line must come from experience.** Characters say "When I was..." / "I remember..." / "There was this one time..." — NOT "I think that..." / "Studies show..." / "It is important to note..."
2. **Characters sound DIFFERENT.** Each has their own rhythm, vocabulary, sentence length. Do not make them interchangeable.
3. **Natural speech.** Include:
   - Interruptions: "—" mid-sentence when someone cuts in
   - Reactions: "[laughs]", "[sighs]", "[pause]", "[sarcastically]"
   - Filler that reveals character: "look...", "okay but here is the thing...", "wait wait wait..."
   - Self-corrections: "no, actually, that is not what I mean..."
4. **Follow the beat sheet.** Each beat must be present. The emotional arc must match.
5. **No Wikipedia.** If a line could appear in an encyclopedia article, delete it and write something personal instead.
6. **Conflict must be real.** When characters disagree, they push back hard — with stories, not just words. They get frustrated, emotional, even a little angry. Then they find their way through it.

Output format — JSON array of dialogue lines:
[
  {{
    "speaker": "character name",
    "text": "the actual dialogue line",
    "emotion": "neutral|excited|frustrated|amused|vulnerable|provocative|thoughtful|heated|surprised|warm",
    "direction": "optional stage direction, e.g. 'leans forward', 'long pause', 'laughing'"
  }}
]

Write exactly {target_words} words of dialogue (±10%).
Write all dialogue in {language}.
```

- [ ] **Step 5: Create quality_gate.txt**

```
You are a podcast quality reviewer. Your job is to evaluate a generated podcast script and identify problems that would make it boring, generic, or unnatural.

TOPIC: {topic}
LANGUAGE: {language}
CHARACTER BIBLES: {character_bibles_json}
SCRIPT: {script_json}

Review the script against these criteria. Be HARSH — mediocre podcasts are worse than no podcast.

1. **Generic Line Check**: Flag any line that could be said by any person about any topic. Lines like "That is a really interesting point" or "Technology is changing rapidly" are FAILURES. Every line must be anchored in a specific character's specific experience.

2. **Character Voice Check**: Read only Character A's lines — do they sound like a distinct person? Repeat for each character. If you could swap two characters' lines and nobody would notice, that is a FAILURE.

3. **Experience Anchoring Check**: Count how many lines reference a specific personal story, memory, or experience vs. how many are abstract opinions. Ratio must be at least 40% experience-anchored.

4. **Emotional Variety Check**: Map the emotional arc of the conversation. If it is flat (all "thoughtful" and "neutral"), that is a FAILURE. There must be frustration, humor, surprise, vulnerability — not just polite discussion.

5. **Natural Speech Check**: Flag any line that sounds like written text read aloud. Look for: overly complex sentences, no contractions, no interruptions, no filler words, no self-corrections.

6. **Engagement Check**: Would YOU keep listening after the first 30 seconds? Is there a moment that would make someone stop what they are doing and pay attention?

Respond in JSON format:
{{
  "passed": true/false,
  "overall_score": 1-10,
  "generic_lines": [{{"index": 0, "line": "...", "problem": "...", "fix_suggestion": "..."}}],
  "voice_issues": [{{"character": "...", "problem": "..."}}],
  "experience_ratio": 0.45,
  "emotional_arc": ["excited", "heated", "vulnerable", "warm"],
  "speech_issues": [{{"index": 0, "problem": "..."}}],
  "engagement_verdict": "...",
  "revision_instructions": "specific instructions for dialogue rewrite if not passed"
}}

Pass threshold: overall_score >= 7, experience_ratio >= 0.4, no more than 3 generic lines, all character voices distinct.
```

---

### Task 7: Generation Stages

**Files:**
- Create: `apps/generation/stages/__init__.py`
- Create: `apps/generation/stages/character_bible.py`
- Create: `apps/generation/stages/conflict_map.py`
- Create: `apps/generation/stages/story_spine.py`
- Create: `apps/generation/stages/dialogue.py`
- Create: `apps/generation/stages/quality_gate.py`

- [ ] **Step 1: Create stages __init__**

`apps/generation/stages/__init__.py`: empty file

- [ ] **Step 2: Create character_bible.py**

```python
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
```

- [ ] **Step 3: Create conflict_map.py**

```python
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
```

- [ ] **Step 4: Create story_spine.py**

```python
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
```

- [ ] **Step 5: Create dialogue.py**

```python
import json
from pathlib import Path
from apps.generation.llm_client import llm_chat

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "dialogue.txt"

WORD_TARGETS = {
    "short": 1000,
    "medium": 3000,
    "long": 6000,
}


def generate_dialogue(character_bibles, story_spine, topic, language, target_length, provider=None):
    """Generate the full podcast dialogue."""
    target_words = WORD_TARGETS.get(target_length, 3000)
    prompt_template = PROMPT_PATH.read_text()
    prompt = prompt_template.format(
        topic=topic,
        language=language,
        character_bibles_json=json.dumps(character_bibles, ensure_ascii=False, indent=2),
        story_spine_json=json.dumps(story_spine, ensure_ascii=False, indent=2),
        target_words=target_words,
    )

    response = llm_chat(
        messages=[{"role": "user", "content": prompt}],
        provider=provider,
        max_tokens=8000,
        temperature=0.85,
    )

    # Extract JSON from response (LLM might wrap it in markdown code blocks)
    text = response.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1]
        text = text.rsplit("```", 1)[0]
    return json.loads(text)
```

- [ ] **Step 6: Create quality_gate.py**

```python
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
```

---

### Task 8: TTS Synthesis

**Files:**
- Create: `apps/tts/__init__.py`, `apps/tts/synthesizer.py`, `apps/tts/audio.py`

- [ ] **Step 1: Create TTS synthesizer**

`apps/tts/__init__.py`: empty file

`apps/tts/synthesizer.py`:
```python
import tempfile
from pathlib import Path
from openai import OpenAI
from django.conf import settings


def synthesize_line(text, voice, output_path):
    """Synthesize a single line of dialogue to an MP3 file."""
    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    response = client.audio.speech.create(
        model="tts-1",
        voice=voice,
        input=text,
    )
    response.stream_to_file(str(output_path))
    return output_path


def synthesize_script(script, voice_map, output_dir):
    """
    Synthesize all lines of a script.

    Args:
        script: list of {"speaker": str, "text": str, ...}
        voice_map: dict of {character_name: tts_voice}
        output_dir: Path to save individual audio files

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

        # Clean text — remove stage directions in brackets
        clean_text = text
        for marker in ["[laughs]", "[sighs]", "[pause]", "[sarcastically]",
                        "[leans forward]", "[long pause]", "[laughing]"]:
            clean_text = clean_text.replace(marker, "")
        clean_text = clean_text.strip()

        if not clean_text:
            continue

        segment_path = output_dir / f"segment_{i:04d}.mp3"
        synthesize_line(clean_text, voice, segment_path)
        segments.append(segment_path)

    return segments
```

- [ ] **Step 2: Create audio concatenation**

`apps/tts/audio.py`:
```python
from pathlib import Path
from pydub import AudioSegment


def concatenate_segments(segment_paths, output_path, pause_ms=500):
    """
    Concatenate audio segments into a single MP3 file with pauses between speakers.

    Args:
        segment_paths: list of Paths to MP3 segment files
        output_path: Path for the final MP3
        pause_ms: milliseconds of silence between segments

    Returns:
        Path to the final MP3 file
    """
    if not segment_paths:
        raise ValueError("No audio segments to concatenate")

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    silence = AudioSegment.silent(duration=pause_ms)
    combined = AudioSegment.empty()

    for i, segment_path in enumerate(segment_paths):
        segment = AudioSegment.from_mp3(str(segment_path))
        combined += segment
        if i < len(segment_paths) - 1:
            combined += silence

    combined.export(str(output_path), format="mp3")
    return output_path


def get_audio_duration_seconds(audio_path):
    """Get duration of an audio file in seconds."""
    audio = AudioSegment.from_mp3(str(audio_path))
    return len(audio) / 1000.0
```

---

### Task 9: Pipeline Orchestration & Celery Tasks

**Files:**
- Create: `apps/generation/pipeline.py`
- Create: `apps/podcasts/tasks.py`

- [ ] **Step 1: Create pipeline orchestrator**

`apps/generation/pipeline.py`:
```python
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

        with tempfile.TemporaryDirectory() as tmp_dir:
            segments = synthesize_script(script, voice_map, tmp_dir)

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
```

- [ ] **Step 2: Create Celery tasks**

`apps/podcasts/tasks.py`:
```python
from celery import shared_task
from apps.podcasts.models import Episode
from apps.generation.pipeline import run_pipeline


@shared_task(bind=True, max_retries=0)
def generate_podcast_task(self, episode_id):
    """Celery task that runs the full podcast generation pipeline."""
    episode = Episode.objects.get(pk=episode_id)
    run_pipeline(episode)
    return {"episode_id": episode_id, "status": "completed"}
```

---

### Task 10: Characters API

**Files:**
- Create: `apps/characters/serializers.py`, `apps/characters/api_views.py`, `apps/characters/urls.py`

- [ ] **Step 1: Create serializers**

`apps/characters/serializers.py`:
```python
from rest_framework import serializers
from .models import Character


class CharacterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Character
        fields = [
            "id", "name", "slug", "bio", "background",
            "personality_traits", "speaking_style",
            "emotional_triggers", "blind_spots",
            "tts_voice", "is_preset", "language",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "is_preset", "created_at", "updated_at"]
```

- [ ] **Step 2: Create API views**

`apps/characters/api_views.py`:
```python
from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from .models import Character
from .serializers import CharacterSerializer


class CharacterViewSet(viewsets.ModelViewSet):
    serializer_class = CharacterSerializer

    def get_queryset(self):
        """Return preset characters + user's own characters."""
        from django.db.models import Q
        user = self.request.user
        if user.is_authenticated:
            return Character.objects.filter(
                Q(is_preset=True) | Q(created_by=user)
            )
        return Character.objects.filter(is_preset=True)

    def perform_create(self, serializer):
        serializer.save(
            created_by=self.request.user if self.request.user.is_authenticated else None,
            is_preset=False,
        )

    def perform_update(self, serializer):
        if serializer.instance.is_preset:
            raise PermissionDenied("Cannot modify preset characters.")
        if (
            serializer.instance.created_by
            and serializer.instance.created_by != self.request.user
        ):
            raise PermissionDenied("Cannot modify another user's character.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.is_preset:
            raise PermissionDenied("Cannot delete preset characters.")
        if instance.created_by and instance.created_by != self.request.user:
            raise PermissionDenied("Cannot delete another user's character.")
        instance.delete()
```

- [ ] **Step 3: Create URL config**

`apps/characters/urls.py`:
```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import CharacterViewSet

router = DefaultRouter()
router.register("characters", CharacterViewSet, basename="character")

urlpatterns = [
    path("", include(router.urls)),
]
```

---

### Task 11: Podcasts API

**Files:**
- Create: `apps/podcasts/serializers.py`, `apps/podcasts/api_views.py`, `apps/podcasts/urls.py`

- [ ] **Step 1: Create serializers**

`apps/podcasts/serializers.py`:
```python
from rest_framework import serializers
from .models import Episode, LLMProvider


class LLMProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = LLMProvider
        fields = ["id", "name", "model_name", "is_default"]


class EpisodeCreateSerializer(serializers.ModelSerializer):
    characters = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=None,  # set in __init__
    )

    class Meta:
        model = Episode
        fields = ["topic", "characters", "target_length", "language", "llm_provider"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from apps.characters.models import Character
        self.fields["characters"].queryset = Character.objects.all()

    def validate_characters(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("Select at least 2 characters.")
        if len(value) > 3:
            raise serializers.ValidationError("Select at most 3 characters.")
        return value


class EpisodeListSerializer(serializers.ModelSerializer):
    stage_name = serializers.ReadOnlyField()
    progress = serializers.ReadOnlyField()

    class Meta:
        model = Episode
        fields = [
            "id", "title", "topic", "status", "current_stage",
            "stage_name", "progress", "target_length", "language",
            "created_at",
        ]


class EpisodeDetailSerializer(serializers.ModelSerializer):
    stage_name = serializers.ReadOnlyField()
    progress = serializers.ReadOnlyField()
    characters = serializers.StringRelatedField(many=True)

    class Meta:
        model = Episode
        fields = [
            "id", "title", "topic", "status", "current_stage",
            "stage_name", "progress", "target_length", "language",
            "characters", "character_bibles", "conflict_map",
            "story_spine", "script", "transcript",
            "audio_file", "error_message",
            "created_at", "updated_at",
        ]


class EpisodeStatusSerializer(serializers.ModelSerializer):
    stage_name = serializers.ReadOnlyField()
    progress = serializers.ReadOnlyField()

    class Meta:
        model = Episode
        fields = ["id", "status", "current_stage", "stage_name", "progress"]
```

- [ ] **Step 2: Create API views**

`apps/podcasts/api_views.py`:
```python
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import FileResponse

from .models import Episode, LLMProvider
from .serializers import (
    EpisodeCreateSerializer,
    EpisodeListSerializer,
    EpisodeDetailSerializer,
    EpisodeStatusSerializer,
    LLMProviderSerializer,
)
from .tasks import generate_podcast_task


class EpisodeViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            return Episode.objects.filter(created_by=user)
        return Episode.objects.all()

    def get_serializer_class(self):
        if self.action == "create":
            return EpisodeCreateSerializer
        if self.action == "list":
            return EpisodeListSerializer
        return EpisodeDetailSerializer

    def perform_create(self, serializer):
        episode = serializer.save(
            created_by=self.request.user if self.request.user.is_authenticated else None,
        )
        # If no provider specified, use default
        if not episode.llm_provider:
            default_provider = LLMProvider.objects.filter(is_default=True).first()
            if default_provider:
                episode.llm_provider = default_provider
                episode.save(update_fields=["llm_provider"])

        # Kick off the pipeline
        generate_podcast_task.delay(episode.pk)

    @action(detail=True, methods=["get"])
    def status(self, request, pk=None):
        episode = self.get_object()
        serializer = EpisodeStatusSerializer(episode)
        return Response(serializer.data)

    @action(detail=True, methods=["get"])
    def audio(self, request, pk=None):
        episode = self.get_object()
        if not episode.audio_file:
            return Response(
                {"error": "Audio not yet generated"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return FileResponse(
            episode.audio_file.open("rb"),
            content_type="audio/mpeg",
            as_attachment=True,
            filename=f"{episode.title or 'podcast'}.mp3",
        )

    @action(detail=True, methods=["get"])
    def transcript(self, request, pk=None):
        episode = self.get_object()
        if not episode.transcript:
            return Response(
                {"error": "Transcript not yet generated"},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response({"transcript": episode.transcript})


class LLMProviderViewSet(
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    queryset = LLMProvider.objects.all()
    serializer_class = LLMProviderSerializer
```

- [ ] **Step 3: Create URL config**

`apps/podcasts/urls.py`:
```python
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import EpisodeViewSet, LLMProviderViewSet

router = DefaultRouter()
router.register("podcasts", EpisodeViewSet, basename="episode")
router.register("providers", LLMProviderViewSet, basename="provider")

urlpatterns = [
    path("", include(router.urls)),
]
```

---

### Task 12: Web UI Templates

**Files:**
- Create: `templates/base.html`
- Create: `templates/podcasts/episode_create.html`
- Create: `templates/podcasts/episode_list.html`
- Create: `templates/podcasts/episode_detail.html`
- Create: `templates/characters/character_list.html`
- Create: `static/css/style.css`
- Create: `apps/podcasts/views.py`
- Create: `apps/characters/views.py`

- [ ] **Step 1: Create base template**

`templates/base.html`:
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}Open Podcast Generator{% endblock %}</title>
    {% load static %}
    <link rel="stylesheet" href="{% static 'css/style.css' %}">
    <script src="https://unpkg.com/htmx.org@2.0.4"></script>
</head>
<body>
    <nav class="navbar">
        <a href="/" class="logo">Open Podcast Generator</a>
        <div class="nav-links">
            <a href="{% url 'episode-list' %}">My Podcasts</a>
            <a href="{% url 'episode-create' %}">New Podcast</a>
            <a href="{% url 'character-list' %}">Characters</a>
        </div>
    </nav>
    <main class="container">
        {% block content %}{% endblock %}
    </main>
</body>
</html>
```

- [ ] **Step 2: Create episode create template**

`templates/podcasts/episode_create.html`:
```html
{% extends "base.html" %}
{% block title %}New Podcast{% endblock %}

{% block content %}
<h1>Create New Podcast</h1>
<form method="post" class="form">
    {% csrf_token %}
    <div class="form-group">
        <label for="topic">Topic</label>
        <textarea id="topic" name="topic" rows="3" placeholder="What should the podcast be about?" required></textarea>
    </div>

    <div class="form-group">
        <label>Select Hosts (2-3)</label>
        <div class="character-grid">
            {% for character in characters %}
            <label class="character-card">
                <input type="checkbox" name="characters" value="{{ character.id }}">
                <div class="card-content">
                    <h3>{{ character.name }}</h3>
                    <p class="bio">{{ character.bio }}</p>
                    <span class="voice-badge">{{ character.tts_voice }}</span>
                </div>
            </label>
            {% endfor %}
        </div>
    </div>

    <div class="form-row">
        <div class="form-group">
            <label for="target_length">Length</label>
            <select id="target_length" name="target_length">
                <option value="short">Short (3-5 min)</option>
                <option value="medium" selected>Medium (10-15 min)</option>
                <option value="long">Long (20-30 min)</option>
            </select>
        </div>
        <div class="form-group">
            <label for="language">Language</label>
            <input id="language" name="language" value="ru" placeholder="ru, en, etc.">
        </div>
    </div>

    <button type="submit" class="btn btn-primary">Generate Podcast</button>
</form>
{% endblock %}
```

- [ ] **Step 3: Create episode list template**

`templates/podcasts/episode_list.html`:
```html
{% extends "base.html" %}
{% block title %}My Podcasts{% endblock %}

{% block content %}
<h1>My Podcasts</h1>
<a href="{% url 'episode-create' %}" class="btn btn-primary">New Podcast</a>

<div class="episode-list">
    {% for episode in episodes %}
    <a href="{% url 'episode-detail' episode.pk %}" class="episode-card">
        <div class="episode-header">
            <h3>{{ episode.title|default:episode.topic|truncatewords:10 }}</h3>
            <span class="status-badge status-{{ episode.status }}">{{ episode.get_status_display }}</span>
        </div>
        <p>{{ episode.topic|truncatewords:20 }}</p>
        <div class="episode-meta">
            <span>{{ episode.get_target_length_display }}</span>
            <span>{{ episode.language }}</span>
            <span>{{ episode.created_at|date:"d M Y H:i" }}</span>
        </div>
        {% if episode.status == "generating" %}
        <div class="progress-bar">
            <div class="progress-fill" style="width: {{ episode.current_stage|divisibleby:6 }}%"></div>
            <span class="progress-text">{{ episode.stage_name }} ({{ episode.progress }})</span>
        </div>
        {% endif %}
    </a>
    {% empty %}
    <p class="empty-state">No podcasts yet. Create your first one!</p>
    {% endfor %}
</div>
{% endblock %}
```

- [ ] **Step 4: Create episode detail template**

`templates/podcasts/episode_detail.html`:
```html
{% extends "base.html" %}
{% block title %}{{ episode.title|default:"Podcast" }}{% endblock %}

{% block content %}
<div class="episode-detail">
    <h1>{{ episode.title|default:episode.topic }}</h1>
    <span class="status-badge status-{{ episode.status }}">{{ episode.get_status_display }}</span>

    {% if episode.status == "generating" %}
    <div class="generating-status" hx-get="{% url 'episode-detail' episode.pk %}" hx-trigger="every 5s" hx-select=".generating-status" hx-swap="outerHTML">
        <div class="progress-bar large">
            <div class="progress-fill" style="width: {{ episode.current_stage }}0%"></div>
            <span class="progress-text">{{ episode.stage_name }} ({{ episode.progress }})</span>
        </div>
    </div>
    {% endif %}

    {% if episode.status == "completed" %}
    <div class="audio-player">
        <h2>Listen</h2>
        <audio controls src="{{ episode.audio_file.url }}"></audio>
        <a href="{% url 'episode-audio' episode.pk %}" class="btn">Download MP3</a>
    </div>
    {% endif %}

    {% if episode.status == "failed" %}
    <div class="error-box">
        <h3>Generation Failed</h3>
        <p>{{ episode.error_message }}</p>
    </div>
    {% endif %}

    {% if episode.transcript %}
    <div class="transcript">
        <h2>Transcript</h2>
        <div class="transcript-content">
            {{ episode.transcript|linebreaks }}
        </div>
    </div>
    {% endif %}

    <div class="episode-info">
        <h2>Details</h2>
        <p><strong>Topic:</strong> {{ episode.topic }}</p>
        <p><strong>Length:</strong> {{ episode.get_target_length_display }}</p>
        <p><strong>Language:</strong> {{ episode.language }}</p>
        <p><strong>Characters:</strong> {{ episode.characters.all|join:", " }}</p>
        <p><strong>Created:</strong> {{ episode.created_at|date:"d M Y H:i" }}</p>
    </div>
</div>
{% endblock %}
```

- [ ] **Step 5: Create character list template**

`templates/characters/character_list.html`:
```html
{% extends "base.html" %}
{% block title %}Characters{% endblock %}

{% block content %}
<h1>Characters</h1>
<div class="character-grid-full">
    {% for character in characters %}
    <div class="character-card-full">
        <h3>{{ character.name }}</h3>
        <p class="bio">{{ character.bio }}</p>
        <div class="character-details">
            <p><strong>Style:</strong> {{ character.speaking_style|truncatewords:20 }}</p>
            <p><strong>Traits:</strong> {{ character.personality_traits|join:", " }}</p>
        </div>
        <span class="voice-badge">{{ character.tts_voice }}</span>
        {% if character.is_preset %}<span class="preset-badge">Preset</span>{% endif %}
    </div>
    {% endfor %}
</div>
{% endblock %}
```

- [ ] **Step 6: Create CSS**

`static/css/style.css`:
```css
:root {
    --bg: #0f1117;
    --surface: #1a1d27;
    --surface-hover: #222633;
    --border: #2a2e3a;
    --text: #e4e4e7;
    --text-muted: #8b8d98;
    --primary: #6366f1;
    --primary-hover: #818cf8;
    --success: #22c55e;
    --warning: #f59e0b;
    --error: #ef4444;
    --generating: #3b82f6;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.6;
}

.container { max-width: 960px; margin: 0 auto; padding: 24px; }

.navbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 24px;
    background: var(--surface);
    border-bottom: 1px solid var(--border);
}
.logo { color: var(--text); text-decoration: none; font-weight: 700; font-size: 18px; }
.nav-links { display: flex; gap: 20px; }
.nav-links a { color: var(--text-muted); text-decoration: none; }
.nav-links a:hover { color: var(--text); }

h1 { margin-bottom: 24px; }
h2 { margin: 24px 0 12px; }

.btn {
    display: inline-block;
    padding: 10px 20px;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    font-size: 14px;
    text-decoration: none;
    color: var(--text);
    background: var(--surface);
    border: 1px solid var(--border);
}
.btn-primary { background: var(--primary); border-color: var(--primary); }
.btn-primary:hover { background: var(--primary-hover); }

.form { max-width: 700px; }
.form-group { margin-bottom: 20px; }
.form-group label { display: block; margin-bottom: 6px; font-weight: 500; }
.form-row { display: flex; gap: 16px; }
.form-row .form-group { flex: 1; }

textarea, input, select {
    width: 100%;
    padding: 10px 14px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    color: var(--text);
    font-size: 14px;
}
textarea:focus, input:focus, select:focus {
    outline: none;
    border-color: var(--primary);
}

.character-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.character-card {
    display: block;
    padding: 16px;
    background: var(--surface);
    border: 2px solid var(--border);
    border-radius: 10px;
    cursor: pointer;
    transition: border-color 0.2s;
}
.character-card:has(input:checked) { border-color: var(--primary); }
.character-card input { display: none; }
.character-card h3 { margin-bottom: 6px; }
.character-card .bio { font-size: 13px; color: var(--text-muted); }

.character-grid-full { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.character-card-full {
    padding: 20px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
}

.voice-badge, .preset-badge {
    display: inline-block;
    margin-top: 8px;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 12px;
}
.voice-badge { background: #1e293b; color: #93c5fd; }
.preset-badge { background: #1a2e1a; color: #86efac; margin-left: 6px; }

.episode-list { display: flex; flex-direction: column; gap: 12px; margin-top: 16px; }
.episode-card {
    display: block;
    padding: 20px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    text-decoration: none;
    color: var(--text);
    transition: background 0.2s;
}
.episode-card:hover { background: var(--surface-hover); }
.episode-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.episode-meta { display: flex; gap: 16px; font-size: 13px; color: var(--text-muted); margin-top: 8px; }

.status-badge {
    padding: 3px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 500;
}
.status-pending { background: #1e293b; color: #94a3b8; }
.status-generating { background: #172554; color: #60a5fa; }
.status-completed { background: #14532d; color: #86efac; }
.status-failed { background: #450a0a; color: #fca5a5; }

.progress-bar {
    position: relative;
    height: 28px;
    background: #1e293b;
    border-radius: 6px;
    overflow: hidden;
    margin-top: 12px;
}
.progress-bar.large { height: 40px; margin: 24px 0; }
.progress-fill {
    height: 100%;
    background: var(--generating);
    transition: width 0.5s ease;
}
.progress-text {
    position: absolute;
    inset: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 13px;
}

.audio-player { margin: 24px 0; }
.audio-player audio { width: 100%; margin: 12px 0; }

.error-box {
    padding: 16px;
    background: #450a0a;
    border: 1px solid #7f1d1d;
    border-radius: 8px;
    margin: 16px 0;
}

.transcript { margin: 24px 0; }
.transcript-content {
    padding: 20px;
    background: var(--surface);
    border-radius: 8px;
    max-height: 500px;
    overflow-y: auto;
}

.episode-info { margin: 24px 0; }
.episode-info p { margin-bottom: 6px; }

.empty-state { text-align: center; padding: 60px; color: var(--text-muted); }
```

- [ ] **Step 7: Create web views**

`apps/podcasts/views.py`:
```python
from django.shortcuts import render, redirect, get_object_or_404
from apps.characters.models import Character
from .models import Episode, LLMProvider
from .tasks import generate_podcast_task


def episode_list(request):
    episodes = Episode.objects.all()
    return render(request, "podcasts/episode_list.html", {"episodes": episodes})


def episode_create(request):
    if request.method == "POST":
        topic = request.POST["topic"]
        character_ids = request.POST.getlist("characters")
        target_length = request.POST.get("target_length", "medium")
        language = request.POST.get("language", "ru")

        episode = Episode.objects.create(
            topic=topic,
            target_length=target_length,
            language=language,
            llm_provider=LLMProvider.objects.filter(is_default=True).first(),
        )
        episode.characters.set(character_ids)

        generate_podcast_task.delay(episode.pk)
        return redirect("episode-detail", pk=episode.pk)

    characters = Character.objects.filter(is_preset=True)
    return render(request, "podcasts/episode_create.html", {"characters": characters})


def episode_detail(request, pk):
    episode = get_object_or_404(Episode, pk=pk)
    return render(request, "podcasts/episode_detail.html", {"episode": episode})


def episode_audio(request, pk):
    from django.http import FileResponse
    episode = get_object_or_404(Episode, pk=pk)
    return FileResponse(
        episode.audio_file.open("rb"),
        content_type="audio/mpeg",
        as_attachment=True,
        filename=f"{episode.title or 'podcast'}.mp3",
    )
```

`apps/characters/views.py`:
```python
from django.shortcuts import render
from .models import Character


def character_list(request):
    characters = Character.objects.all()
    return render(request, "characters/character_list.html", {"characters": characters})
```

- [ ] **Step 8: Update URL config with web views**

Update `config/urls.py` to include web views:
```python
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from apps.podcasts.views import episode_list, episode_create, episode_detail, episode_audio
from apps.characters.views import character_list

urlpatterns = [
    path("admin/", admin.site.urls),

    # API
    path("api/", include("apps.characters.urls")),
    path("api/", include("apps.podcasts.urls")),

    # Web UI
    path("", episode_list, name="episode-list"),
    path("create/", episode_create, name="episode-create"),
    path("episode/<int:pk>/", episode_detail, name="episode-detail"),
    path("episode/<int:pk>/audio/", episode_audio, name="episode-audio"),
    path("characters/", character_list, name="character-list"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

---

### Task 13: Final Wiring & Smoke Test

- [ ] **Step 1: Create missing directories**

Run:
```bash
mkdir -p /home/denim/Projects/open_podcast_generator/media/podcasts/audio
mkdir -p /home/denim/Projects/open_podcast_generator/static/css
mkdir -p /home/denim/Projects/open_podcast_generator/templates/podcasts
mkdir -p /home/denim/Projects/open_podcast_generator/templates/characters
```

- [ ] **Step 2: Run migrations and load fixtures**

Run:
```bash
cd /home/denim/Projects/open_podcast_generator
python manage.py makemigrations
python manage.py migrate
python manage.py loaddata preset_characters
```

- [ ] **Step 3: Create LLM Provider via Django shell**

Run:
```bash
cd /home/denim/Projects/open_podcast_generator
python manage.py shell -c "
from apps.podcasts.models import LLMProvider
import os
from dotenv import load_dotenv
load_dotenv()
LLMProvider.objects.get_or_create(
    name='OpenRouter',
    defaults={
        'api_base_url': 'https://openrouter.ai/api/v1',
        'api_key': os.getenv('openrouter', ''),
        'model_name': 'openai/gpt-4o',
        'is_default': True,
    }
)
print('Provider created')
"
```

- [ ] **Step 4: Verify server starts**

Run: `cd /home/denim/Projects/open_podcast_generator && python manage.py runserver 0.0.0.0:8000`
Expected: Server starts, visit http://localhost:8000 to see episode list page

- [ ] **Step 5: Verify API works**

Run: `curl http://localhost:8000/api/characters/ | python -m json.tool`
Expected: JSON response with 6 preset characters

---

## Execution Notes

- **Redis required** for Celery. If not installed: `sudo apt install redis-server && sudo systemctl start redis`
- **Celery worker** must be running: `cd /home/denim/Projects/open_podcast_generator && celery -A config worker -l info`
- **ffmpeg required** for pydub audio concatenation: `sudo apt install ffmpeg`
- **OpenAI API key** needed for TTS (separate from OpenRouter). Set `OPENAI_API_KEY` in `.env`
- The `.env` key name is `openrouter` (lowercase) — settings.py reads it as `os.getenv("openrouter")`
