from decimal import Decimal

from django.db import models

from tenants.models import Organization


class Plant(models.Model):
    class AssetType(models.TextChoices):
        SOLAR = "SOLAR", "Solar PV"
        BESS = "BESS", "Battery Storage"
        HYBRID = "HYBRID", "Solar + BESS Hybrid"

    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="plants",
    )
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=32, unique=True)
    asset_type = models.CharField(max_length=16, choices=AssetType.choices)
    max_export_mw = models.DecimalField(max_digits=8, decimal_places=3)
    max_import_mw = models.DecimalField(max_digits=8, decimal_places=3, default=Decimal("0.000"))
    grid_limit_mw = models.DecimalField(max_digits=8, decimal_places=3)
    timezone = models.CharField(max_length=64, default="Europe/Chisinau")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} ({self.name})"
