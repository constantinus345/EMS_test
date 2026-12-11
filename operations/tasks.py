from datetime import date

import requests
from celery import shared_task
from django.conf import settings

from operations.services import execute_dispatch_order, settle_plant_day
from plants.models import Plant


@shared_task(autoretry_for=(Exception,), retry_backoff=True, max_retries=5)
def execute_dispatch_order_task(order_id: int) -> str:
    """Execute an approved dispatch order against the site gateway."""
    order = execute_dispatch_order(order_id)
    return order.status


@shared_task
def fetch_day_prices_task(country_code: str, date_str: str) -> dict:
    """Prefetch daily market price curve from upstream market API."""
    url = f"{settings.MARKET_PRICE_API_URL.rstrip('/')}/v1/prices/daily"
    response = requests.get(url, params={"country": country_code, "date": date_str})
    response.raise_for_status()
    return response.json()


@shared_task
def run_daily_settlement_task(date_str: str) -> int:
    """Run daily financial settlement for all active plants."""
    target_date = date.fromisoformat(date_str)
    total_records = 0

    for plant in Plant.objects.filter(is_active=True):
        # Ensure upstream prices are published before settling each plant
        fetch_day_prices_task.delay(plant.organization.country_code, date_str).get()
        records = settle_plant_day(plant, target_date)
        total_records += len(records)

    return total_records
