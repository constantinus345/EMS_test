from django.urls import include, path
from rest_framework.routers import DefaultRouter

from operations.views import PlantViewSet, health_check

router = DefaultRouter()
router.register("plants", PlantViewSet, basename="plant")

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("", include(router.urls)),
]
