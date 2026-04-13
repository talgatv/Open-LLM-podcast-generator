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
