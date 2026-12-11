from datetime import date

from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from operations.models import DispatchOrder, SettlementRecord
from operations.serializers import DispatchOrderSerializer, PlantSerializer
from operations.services import approve_dispatch_order
from plants.models import Plant
from tenants.models import Membership
from tenants.permissions import HasOrganizationRole, get_user_org_ids


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({"status": "ok"})


class PlantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PlantSerializer
    permission_classes = [HasOrganizationRole]

    def get_queryset(self):
        org_ids = get_user_org_ids(self.request.user)
        return Plant.objects.select_related("organization").filter(organization_id__in=org_ids)


class DispatchOrderViewSet(viewsets.ModelViewSet):
    queryset = DispatchOrder.objects.all()
    serializer_class = DispatchOrderSerializer
    permission_classes = [HasOrganizationRole]
    allowed_roles = (
        Membership.Role.ADMIN,
        Membership.Role.TRADER,
        Membership.Role.OPERATOR,
    )

    def list(self, request, *args, **kwargs):
        org_ids = get_user_org_ids(request.user)
        qs = self.queryset.filter(plant__organization_id__in=org_ids)
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def approve(self, request, pk=None):
        order = self.get_object()
        approve_dispatch_order(order, actor=request.user)
        return Response(self.get_serializer(order).data, status=status.HTTP_200_OK)


class DailySettlementSummaryView(APIView):
    permission_classes = [HasOrganizationRole]

    def get(self, request):
        date_str = request.query_params.get("date")
        if not date_str:
            return Response(
                {"detail": "Query parameter 'date' (YYYY-MM-DD) is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        target_date = date.fromisoformat(date_str)
        org_ids = get_user_org_ids(request.user)
        plants = Plant.objects.filter(organization_id__in=org_ids)

        summary = []
        for plant in plants:
            records = SettlementRecord.objects.filter(
                plant=plant,
                interval_start__date=target_date,
            )
            total_mwh = sum(r.energy_mwh for r in records)
            total_eur = sum(r.amount_eur for r in records)
            summary.append(
                {
                    "plant_code": plant.code,
                    "organization": plant.organization.name,
                    "intervals": len(records),
                    "total_energy_mwh": round(total_mwh, 3),
                    "total_amount_eur": round(total_eur, 2),
                }
            )
        return Response({"date": date_str, "plants": summary})
