from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

from operations.models import DispatchOrder, SettlementRecord
from operations.services import execute_dispatch_order, settle_plant_day


@patch("operations.tasks.execute_dispatch_order_task.delay")
def test_create_and_approve_dispatch_order(mock_delay, api_client, trader_a, plant_a):
    api_client.force_authenticate(user=trader_a)

    create_resp = api_client.post(
        "/api/dispatch-orders/",
        {
            "plant": plant_a.id,
            "target_mw": "10.000",
            "interval_start": "2026-06-15T10:00:00Z",
            "interval_end": "2026-06-15T10:15:00Z",
            "idempotency_key": "order-001",
        },
        format="json",
    )
    assert create_resp.status_code == 201
    order_id = create_resp.json()["id"]

    approve_resp = api_client.post(f"/api/dispatch-orders/{order_id}/approve/")
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == DispatchOrder.Status.APPROVED
    mock_delay.assert_called_once_with(order_id)


@patch("operations.services.requests.post")
def test_execute_dispatch_order_updates_status(mock_post, trader_a, plant_a):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"reference": "gw-ref-123"}
    mock_post.return_value = mock_resp

    order = DispatchOrder.objects.create(
        plant=plant_a,
        target_mw=Decimal("12.000"),
        interval_start=datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc),
        interval_end=datetime(2026, 6, 15, 10, 15, tzinfo=timezone.utc),
        status=DispatchOrder.Status.APPROVED,
        idempotency_key="order-002",
        created_by=trader_a,
    )

    updated = execute_dispatch_order(order.id)
    assert updated.status == DispatchOrder.Status.EXECUTED
    assert updated.gateway_reference == "gw-ref-123"


@patch("operations.services.requests.get")
def test_settle_plant_day_and_daily_summary(mock_get, api_client, trader_a, plant_a):
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"price_eur_mwh": 120.0}
    mock_get.return_value = mock_resp

    DispatchOrder.objects.create(
        plant=plant_a,
        target_mw=Decimal("10.000"),
        interval_start=datetime(2026, 6, 15, 10, 0, tzinfo=timezone.utc),
        interval_end=datetime(2026, 6, 15, 10, 15, tzinfo=timezone.utc),
        status=DispatchOrder.Status.EXECUTED,
        idempotency_key="order-003",
        created_by=trader_a,
    )

    records = settle_plant_day(plant_a, date(2026, 6, 15))
    assert len(records) == 1
    assert SettlementRecord.objects.count() == 1
    assert records[0].amount_eur == 300.0

    api_client.force_authenticate(user=trader_a)
    summary_resp = api_client.get("/api/settlements/daily/?date=2026-06-15")
    assert summary_resp.status_code == 200
    assert summary_resp.json()["plants"][0]["total_amount_eur"] == 300.0
