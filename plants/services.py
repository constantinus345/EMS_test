from decimal import Decimal

from django.core.exceptions import ValidationError

from plants.models import Plant


def validate_dispatch_setpoint(plant: Plant, target_mw: Decimal) -> None:
    """Validate that a dispatch setpoint respects plant capability and grid-operator limits.

    Sign convention:
      - target_mw > 0: export / discharge to grid
      - target_mw < 0: import / charge from grid
    """
    if not plant.is_active:
        raise ValidationError(f"Plant {plant.code} is not active.")
    if target_mw > plant.max_export_mw:
        raise ValidationError(
            f"Export setpoint {target_mw} MW exceeds max_export_mw ({plant.max_export_mw} MW)."
        )
    if target_mw < -plant.max_import_mw:
        raise ValidationError(
            f"Import setpoint {target_mw} MW exceeds max_import_mw ({plant.max_import_mw} MW)."
        )
    if abs(target_mw) > plant.grid_limit_mw:
        raise ValidationError(
            f"Setpoint magnitude {abs(target_mw)} MW exceeds grid_limit_mw "
            f"({plant.grid_limit_mw} MW)."
        )
