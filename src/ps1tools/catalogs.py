"""Pan-STARRS DR2 catalog access via the anonymous MAST REST API."""

from __future__ import annotations

from typing import Any

import pandas as pd
import requests

BASE_URL = "https://catalogs.mast.stsci.edu/api/v0.1/panstarrs"


def cone_search(
    ra: float,
    dec: float,
    radius_arcsec: float,
    *,
    table: str = "mean",
    release: str = "dr2",
    columns: list[str] | None = None,
    constraints: dict[str, Any] | None = None,
    timeout: int = 60,
) -> pd.DataFrame:
    """Cone search the PS1 catalog. Returns a DataFrame.

    Tables:
      mean      - mean photometry per object
      stack     - stack photometry (includes nDetections=0 sources)
      detection - per-epoch detections (the time-series table)
    """
    params: dict[str, Any] = {"ra": ra, "dec": dec, "radius": radius_arcsec / 3600.0}
    if columns:
        params["columns"] = ",".join(columns)
    if constraints:
        params.update(constraints)
    url = f"{BASE_URL}/{release}/{table}.csv"
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    if not r.text.strip():
        return pd.DataFrame()
    from io import StringIO
    return pd.read_csv(StringIO(r.text))


def detections_for_object(
    object_id: int,
    *,
    release: str = "dr2",
    timeout: int = 60,
) -> pd.DataFrame:
    """All detections (per-epoch measurements) for one PS1 object."""
    url = f"{BASE_URL}/{release}/detection.csv"
    r = requests.get(url, params={"objID": object_id}, timeout=timeout)
    r.raise_for_status()
    if not r.text.strip():
        return pd.DataFrame()
    from io import StringIO
    return pd.read_csv(StringIO(r.text))
