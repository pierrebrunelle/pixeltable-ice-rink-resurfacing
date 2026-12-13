"""UDFs for the ice rink resurfacing pipeline: pure Python, no table imports."""

import pixeltable as pxt

# Ice below this thickness (mm) is too thin to skate on safely.
MIN_THICKNESS_MM = 25.0
# A surface warmer than this (deg C) turns soft and needs a cold flood.
MAX_SURFACE_TEMP_C = -3.0
# Skaters since the last flood after which the surface is chewed up.
SKATERS_PER_FLOOD = 120


@pxt.udf
def ice_condition(thickness_mm: float, surface_temp_c: float, skaters: int) -> str:
    """Classify one ice check: 'close' (too thin), 'resurface' (soft or chewed up) or 'ok'."""
    if thickness_mm < MIN_THICKNESS_MM:
        return 'close'
    if surface_temp_c > MAX_SURFACE_TEMP_C or skaters >= SKATERS_PER_FLOOD:
        return 'resurface'
    return 'ok'
