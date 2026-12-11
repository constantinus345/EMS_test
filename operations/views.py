from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from operations.serializers import PlantSerializer
from plants.models import Plant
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
