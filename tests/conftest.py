from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from plants.models import Plant
from tenants.models import Membership, Organization

User = get_user_model()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture
def org_a(db) -> Organization:
    return Organization.objects.create(
        name="Alpha Energy",
        slug="alpha-energy",
        country_code="MD",
        timezone="Europe/Chisinau",
    )


@pytest.fixture
def org_b(db) -> Organization:
    return Organization.objects.create(
        name="Beta Grid",
        slug="beta-grid",
        country_code="RO",
        timezone="Europe/Bucharest",
    )


@pytest.fixture
def trader_a(db, org_a):
    user = User.objects.create_user(username="trader_a", password="password123")
    Membership.objects.create(user=user, organization=org_a, role=Membership.Role.TRADER)
    return user


@pytest.fixture
def viewer_a(db, org_a):
    user = User.objects.create_user(username="viewer_a", password="password123")
    Membership.objects.create(user=user, organization=org_a, role=Membership.Role.VIEWER)
    return user


@pytest.fixture
def trader_b(db, org_b):
    user = User.objects.create_user(username="trader_b", password="password123")
    Membership.objects.create(user=user, organization=org_b, role=Membership.Role.TRADER)
    return user


@pytest.fixture
def plant_a(db, org_a) -> Plant:
    return Plant.objects.create(
        organization=org_a,
        name="North BESS 1",
        code="ALPHA-BESS-01",
        asset_type=Plant.AssetType.BESS,
        max_export_mw=Decimal("25.000"),
        max_import_mw=Decimal("20.000"),
        grid_limit_mw=Decimal("20.000"),
        timezone="Europe/Chisinau",
    )


@pytest.fixture
def plant_b(db, org_b) -> Plant:
    return Plant.objects.create(
        organization=org_b,
        name="South Solar 1",
        code="BETA-SOLAR-01",
        asset_type=Plant.AssetType.SOLAR,
        max_export_mw=Decimal("40.000"),
        max_import_mw=Decimal("0.000"),
        grid_limit_mw=Decimal("35.000"),
        timezone="Europe/Bucharest",
    )
