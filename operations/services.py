from datetime import date, datetime, time, timedelta

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from operations.models import DispatchOrder, SettlementRecord
from plants.models import Plant


def approve_dispatch_order(order: DispatchOrder, actor) -> DispatchOrder:
    """Approve a dispatch order and trigger asynchronous gateway execution."""
    from operations.tasks import execute_dispatch_order_task

    with transaction.atomic():
        order.status = DispatchOrder.Status.APPROVED
        order.approved_by = actor
        order.approved_at = timezone.now()
        order.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
        execute_dispatch_order_task.delay(order.id)
    return order


def execute_dispatch_order(order_id: int) -> DispatchOrder:
    """Send approved dispatch setpoint to the site PLC gateway."""
    with transaction.atomic():
        order = (
            DispatchOrder.objects.select_for_update()
            .select_related("plant")
            .get(pk=order_id)
        )
        url = f"{settings.SITE_GATEWAY_BASE_URL.rstrip('/')}/v1/plants/{order.plant.code}/setpoint"
        response = requests.post(
            url,
            json={"target_mw": float(order.target_mw)},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()

        order.status = DispatchOrder.Status.EXECUTED
        order.gateway_reference = payload.get("reference", "")
        order.executed_at = timezone.now()
        order.save(update_fields=["status", "gateway_reference", "executed_at", "updated_at"])
        return order


def fetch_market_price_eur_mwh(country_code: str, interval_start: datetime) -> float:
    """Fetch day-ahead market clearing price for a given country and interval."""
    url = f"{settings.MARKET_PRICE_API_URL.rstrip('/')}/v1/prices"
    try:
        response = requests.get(
            url,
            params={
                "country": country_code,
                "timestamp": interval_start.isoformat(),
            },
        )
        response.raise_for_status()
        return float(response.json()["price_eur_mwh"])
    except Exception:
        # Fallback if the market price API is temporarily unreachable
        return 0.0


def settle_plant_day(plant: Plant, local_date: date) -> list[SettlementRecord]:
    """Calculate financial settlement records for executed orders on a given day."""
    day_start = datetime.combine(local_date, time.min)
    day_end = day_start + timedelta(hours=24)

    orders = DispatchOrder.objects.filter(
        plant=plant,
        status=DispatchOrder.Status.EXECUTED,
        interval_start__gte=day_start,
        interval_start__lt=day_end,
    )

    records: list[SettlementRecord] = []
    for order in orders:
        price = fetch_market_price_eur_mwh(plant.organization.country_code, order.interval_start)
        energy_mwh = abs(float(order.target_mw)) * 0.25
        amount_eur = energy_mwh * price
        record = SettlementRecord.objects.create(
            plant=plant,
            dispatch_order=order,
            interval_start=order.interval_start,
            interval_end=order.interval_end,
            energy_mwh=energy_mwh,
            price_eur_mwh=price,
            amount_eur=amount_eur,
        )
        records.append(record)
    return records
