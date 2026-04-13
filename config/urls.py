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
