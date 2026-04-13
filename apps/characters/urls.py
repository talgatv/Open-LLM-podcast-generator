from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import CharacterViewSet

router = DefaultRouter()
router.register("characters", CharacterViewSet, basename="character")

urlpatterns = [
    path("", include(router.urls)),
]
