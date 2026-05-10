"""JPL Horizons wrapper. Predicted RA/Dec for solar-system objects."""

from __future__ import annotations

import numpy as np
import pandas as pd
from astropy.time import Time
from astroquery.jplhorizons import Horizons


def ephemeris(
    designation: str,
    start_mjd: float,
    stop_mjd: float,
    step_days: float = 7.0,
    *,
    location: str = "F51",  # Pan-STARRS 1, Haleakala
) -> pd.DataFrame:
    """RA/Dec/magnitude grid. Default observer is PS1 itself (F51)."""
    epochs = {
        "start": Time(start_mjd, format="mjd").iso[:10],
        "stop": Time(stop_mjd + 1e-6, format="mjd").iso[:10],
        "step": f"{int(step_days)}d",
    }
    obj = Horizons(id=designation, location=location, epochs=epochs)
    eph = obj.ephemerides()

    mag = None
    for col in ("V", "Tmag", "Nmag"):
        if col in eph.colnames:
            mag = np.asarray(eph[col])
            break

    return pd.DataFrame({
        "mjd": Time(np.asarray(eph["datetime_jd"]), format="jd").mjd,
        "ra_deg": np.asarray(eph["RA"]),
        "dec_deg": np.asarray(eph["DEC"]),
        "mag": mag,
        "delta_au": np.asarray(eph["delta"]),
        "r_au": np.asarray(eph["r"]),
    })
