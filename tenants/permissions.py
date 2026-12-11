from collections.abc import Collection

from django.contrib.auth.models import AbstractBaseUser
from rest_framework.permissions import BasePermission

from tenants.models import Membership


def get_user_org_ids(
    user: AbstractBaseUser,
    *,
    roles: Collection[str] | None = None,
) -> set[int]:
    if not user or not user.is_authenticated:
        return set()
    qs = Membership.objects.filter(user=user)
    if roles is not None:
        qs = qs.filter(role__in=roles)
    return set(qs.values_list("organization_id", flat=True))


def has_org_role(
    user: AbstractBaseUser,
    organization_id: int,
    roles: Collection[str],
) -> bool:
    if not user or not user.is_authenticated:
        return False
    return Membership.objects.filter(
        user=user,
        organization_id=organization_id,
        role__in=roles,
    ).exists()


class HasOrganizationRole(BasePermission):
    """Reusable DRF permission enforcing tenant membership and allowed roles."""

    allowed_roles: tuple[str, ...] = (
        Membership.Role.ADMIN,
        Membership.Role.TRADER,
        Membership.Role.OPERATOR,
        Membership.Role.VIEWER,
    )

    def has_permission(self, request, view) -> bool:
        roles = getattr(view, "allowed_roles", self.allowed_roles)
        return bool(get_user_org_ids(request.user, roles=roles))

    def has_object_permission(self, request, view, obj) -> bool:
        roles = getattr(view, "allowed_roles", self.allowed_roles)
        org_id = getattr(obj, "organization_id", None)
        if org_id is None and hasattr(obj, "plant"):
            org_id = obj.plant.organization_id
        if org_id is None:
            return False
        return has_org_role(request.user, org_id, roles)
