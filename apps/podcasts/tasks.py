from celery import shared_task
from apps.podcasts.models import Episode
from apps.generation.pipeline import run_pipeline


@shared_task(bind=True, max_retries=0)
def generate_podcast_task(self, episode_id):
    """Celery task that runs the full podcast generation pipeline."""
    episode = Episode.objects.get(pk=episode_id)
    run_pipeline(episode)
    return {"episode_id": episode_id, "status": "completed"}
