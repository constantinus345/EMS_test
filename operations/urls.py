from django.urls import include, path
from rest_framework.routers import DefaultRouter

from operations.views import (
    DailySettlementSummaryView,
    DispatchOrderViewSet,
    PlantViewSet,
    health_check,
)

router = DefaultRouter()
router.register("plants", PlantViewSet, basename="plant")
router.register("dispatch-orders", DispatchOrderViewSet, basename="dispatch-order")

urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("settlements/daily/", DailySettlementSummaryView.as_view(), name="daily-settlement"),
    path("", include(router.urls)),
]
