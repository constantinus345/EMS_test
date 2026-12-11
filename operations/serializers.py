from rest_framework import serializers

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
