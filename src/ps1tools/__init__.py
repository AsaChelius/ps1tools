"""Pan-STARRS DR2 caveat helpers and stack/warp lightcurve assembler."""

from __future__ import annotations

from ps1tools.catalogs import cone_search, detections_for_object
from ps1tools.caveats import MISSING_STRIPS, caveat_flags, is_in_footprint
from ps1tools.ephemeris import ephemeris
from ps1tools.images import (
    asinh_to_linear,
    stack_cutout,
    stack_filenames,
)

__version__ = "0.1.0"

__all__ = [
    "MISSING_STRIPS",
    "__version__",
    "asinh_to_linear",
    "caveat_flags",
    "cone_search",
    "detections_for_object",
    "ephemeris",
    "is_in_footprint",
    "main",
    "stack_cutout",
    "stack_filenames",
]


def main() -> None:
    print(f"ps1tools {__version__}")
    print("PS1 DR2 anonymous catalog and image access.")
