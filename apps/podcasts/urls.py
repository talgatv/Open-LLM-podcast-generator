from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import EpisodeViewSet, LLMProviderViewSet

router = DefaultRouter()
router.register("podcasts", EpisodeViewSet, basename="episode")
router.register("providers", LLMProviderViewSet, basename="provider")

urlpatterns = [
    path("", include(router.urls)),
]
