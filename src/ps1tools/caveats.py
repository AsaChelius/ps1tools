"""Detection of PS1 DR2 known footgun regions.

Source: https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812214/PS1+DR2+caveats
"""

from __future__ import annotations

# 4.9 deg^2 of silently missing data in DR2 (per the caveats page).
# Approximate bounding boxes from the caveats list (RA/Dec in deg).
MISSING_STRIPS: list[tuple[float, float, float, float]] = [
    # ra_min, ra_max, dec_min, dec_max
    (   0.0,  10.0,  -29.0, -27.0),
    (  90.0, 100.0,  -29.0, -27.0),
    ( 175.0, 185.0,  -29.0, -27.0),
    ( 265.0, 275.0,  -29.0, -27.0),
]


def caveat_flags(ra: float, dec: float) -> list[str]:
    """Return human-readable warnings for PS1 DR2 footguns at (ra, dec)."""
    flags: list[str] = []
    if dec > 85.0:
        flags.append(
            "polar zone (dec > +85): stack astrometry has ~0.5\" "
            "systematic offset; mean astrometry preferred"
        )
    if dec < -30.0:
        flags.append("south of dec = -30: outside PS1 footprint (no data)")
    for ra_lo, ra_hi, dec_lo, dec_hi in MISSING_STRIPS:
        if ra_lo <= ra <= ra_hi and dec_lo <= dec <= dec_hi:
            flags.append(
                f"falls in known missing strip "
                f"({ra_lo}-{ra_hi}, {dec_lo}-{dec_hi}); "
                "DR2 silently has no coverage here"
            )
            break
    return flags


def is_in_footprint(ra: float, dec: float) -> bool:
    """Coarse check: is this position inside the PS1 footprint?"""
    if dec < -30.0 or dec > 90.0:
        return False
    if any(c.startswith("falls in known missing strip") for c in caveat_flags(ra, dec)):
        return False
    return True
