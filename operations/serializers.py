from rest_framework import serializers

from operations.models import DispatchOrder
from plants.models import Plant


class PlantSerializer(serializers.ModelSerializer):
    organization_slug = serializers.CharField(source="organization.slug", read_only=True)

    class Meta:
        model = Plant
        fields = [
            "id",
            "organization",
            "organization_slug",
            "name",
            "code",
            "asset_type",
            "max_export_mw",
            "max_import_mw",
            "grid_limit_mw",
            "timezone",
            "is_active",
        ]
        read_only_fields = fields


class DispatchOrderSerializer(serializers.ModelSerializer):
    plant = serializers.PrimaryKeyRelatedField(queryset=Plant.objects.all())

    class Meta:
        model = DispatchOrder
        fields = [
            "id",
            "plant",
            "target_mw",
            "interval_start",
            "interval_end",
            "status",
            "idempotency_key",
            "gateway_reference",
            "created_by",
            "approved_by",
            "approved_at",
            "executed_at",
        ]
        read_only_fields = [
            "status",
            "gateway_reference",
            "created_by",
            "approved_by",
            "approved_at",
            "executed_at",
        ]

    def validate(self, attrs):
        plant = attrs["plant"]
        target_mw = attrs["target_mw"]
        if target_mw > plant.max_export_mw or target_mw > plant.grid_limit_mw:
            raise serializers.ValidationError("Setpoint exceeds plant limit.")
        return attrs
