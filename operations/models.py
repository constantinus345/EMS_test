from django.conf import settings
from django.db import models

from plants.models import Plant
from tenants.models import Organization


class DispatchOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        APPROVED = "APPROVED", "Approved"
        DISPATCHING = "DISPATCHING", "Dispatching"
        EXECUTED = "EXECUTED", "Executed"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"

    plant = models.ForeignKey(
        Plant,
        on_delete=models.PROTECT,
        related_name="dispatch_orders",
    )
    target_mw = models.DecimalField(max_digits=8, decimal_places=3)
    interval_start = models.DateTimeField()
    interval_end = models.DateTimeField()
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    idempotency_key = models.CharField(max_length=64, unique=True)
    gateway_reference = models.CharField(max_length=128, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_dispatch_orders",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="approved_dispatch_orders",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-interval_start", "-id"]
        indexes = [
            models.Index(fields=["plant", "interval_start"], name="idx_dispatch_plant_start"),
            models.Index(fields=["status", "interval_start"], name="idx_dispatch_status_start"),
        ]

    def __str__(self) -> str:
        return (
            f"Order#{self.pk} {self.plant.code} {self.target_mw}MW "
            f"[{self.interval_start.isoformat()}..{self.interval_end.isoformat()}] ({self.status})"
        )


class AuditLog(models.Model):
    organization = models.ForeignKey(
        Organization,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=64)
    resource_type = models.CharField(max_length=64)
    resource_id = models.CharField(max_length=64)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.action} {self.resource_type}:{self.resource_id}"


class SettlementRecord(models.Model):
    plant = models.ForeignKey(
        Plant,
        on_delete=models.CASCADE,
        related_name="settlement_records",
    )
    dispatch_order = models.ForeignKey(
        DispatchOrder,
        on_delete=models.CASCADE,
        related_name="settlement_records",
    )
    interval_start = models.DateTimeField()
    interval_end = models.DateTimeField()
    energy_mwh = models.FloatField()
    price_eur_mwh = models.FloatField()
    amount_eur = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-interval_start", "-id"]

    def __str__(self) -> str:
        return f"Settlement#{self.pk} {self.plant.code} {self.amount_eur:.2f} EUR"
