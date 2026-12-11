from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from plants.services import validate_dispatch_setpoint


def test_health_check(api_client):
    response = api_client.get("/api/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_plants_endpoint_enforces_tenant_isolation(api_client, trader_a, plant_a, plant_b):
    api_client.force_authenticate(user=trader_a)

    list_resp = api_client.get("/api/plants/")
    assert list_resp.status_code == 200
    codes = [item["code"] for item in list_resp.json()]
    assert codes == [plant_a.code]

    cross_tenant_resp = api_client.get(f"/api/plants/{plant_b.id}/")
    assert cross_tenant_resp.status_code == 404


def test_validate_dispatch_setpoint_respects_capability_and_grid_limit(plant_a):
    # Within capability and grid_limit (20 MW)
    validate_dispatch_setpoint(plant_a, Decimal("18.500"))
    validate_dispatch_setpoint(plant_a, Decimal("-15.000"))

    # Exceeds grid limit (20 MW) even though max_export_mw is 25 MW
    with pytest.raises(ValidationError, match="grid_limit_mw"):
        validate_dispatch_setpoint(plant_a, Decimal("22.000"))

    # Exceeds import capability (-20 MW)
    with pytest.raises(ValidationError, match="max_import_mw"):
        validate_dispatch_setpoint(plant_a, Decimal("-21.000"))
