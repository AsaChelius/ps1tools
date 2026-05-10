"""Recover a known main-belt asteroid in PS1 DR2 single-epoch detections.

For asteroid (2250), predict its position over the PS1 era at weekly cadence
and cone-search the per-epoch detection table around each predicted spot.
Plot the predicted track and the recovered detections with their magnitudes.
"""

from __future__ import annotations

import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ps1tools.catalogs import cone_search
from ps1tools.caveats import is_in_footprint
from ps1tools.ephemeris import ephemeris

DESIGNATION = sys.argv[1] if len(sys.argv) > 1 else "2250"
START_MJD = 55197.0  # 2010-01-01
STOP_MJD = 56828.0   # 2014-07-21
STEP_DAYS = 7.0
SEARCH_RADIUS_ARCSEC = 5.0
TIME_TOLERANCE_DAYS = 0.5
PS1_FILTERS = {1: "g", 2: "r", 3: "i", 4: "z", 5: "y"}


def main() -> None:
    print(f"Predicting ({DESIGNATION}) over PS1 era at {STEP_DAYS}-day cadence ...")
    eph = ephemeris(DESIGNATION, START_MJD, STOP_MJD, step_days=STEP_DAYS)
    eph["in_footprint"] = [is_in_footprint(r, d)
                            for r, d in zip(eph["ra_deg"], eph["dec_deg"])]
    in_fp = eph[eph["in_footprint"]].reset_index(drop=True)
    print(f"  {len(eph)} predicted positions; {len(in_fp)} in PS1 footprint")
    print(f"  predicted V mag range: {eph['mag'].min():.1f} to {eph['mag'].max():.1f}")

    print(f"\nQuerying PS1 detection table at each predicted position ...")
    matches: list[dict] = []
    for i, row in in_fp.iterrows():
        try:
            df = cone_search(
                row["ra_deg"], row["dec_deg"], SEARCH_RADIUS_ARCSEC,
                table="detection",
                columns=["objID", "obsTime", "ra", "dec", "psfFlux",
                         "psfFluxErr", "filterID", "expTime"],
            )
        except Exception as e:
            print(f"  [{i}] error: {e}")
            continue
        if df.empty:
            continue
        # keep detections within +/- tolerance days of predicted MJD
        time_match = df[np.abs(df["obsTime"] - row["mjd"]) < TIME_TOLERANCE_DAYS]
        for _, det in time_match.iterrows():
            mag = -2.5 * np.log10(det["psfFlux"]) + 8.90 if det["psfFlux"] > 0 else np.nan
            matches.append({
                "mjd": float(det["obsTime"]),
                "pred_mjd": float(row["mjd"]),
                "ra": float(det["ra"]),
                "dec": float(det["dec"]),
                "pred_ra": float(row["ra_deg"]),
                "pred_dec": float(row["dec_deg"]),
                "filter": PS1_FILTERS.get(int(det["filterID"]), "?"),
                "psfFlux": float(det["psfFlux"]),
                "mag": mag,
                "pred_mag": float(row["mag"]),
            })
        if (i + 1) % 20 == 0:
            print(f"  {i+1}/{len(in_fp)} epochs scanned, {len(matches)} matches so far")

    print(f"\nFound {len(matches)} PS1 detections matching ({DESIGNATION})'s predicted track")
    if not matches:
        sys.exit("no detections recovered")

    df = pd.DataFrame(matches)
    df.to_csv(f"ps1_recovery_{DESIGNATION}.csv", index=False)
    print(f"  saved ps1_recovery_{DESIGNATION}.csv")
    print(f"  filters detected: {sorted(df['filter'].unique())}")
    print(f"  mag range:        {df['mag'].min():.1f} - {df['mag'].max():.1f}")
    print(f"  unique epochs:    {df['mjd'].nunique()}")

    # Lightcurve plot
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(eph["mjd"], eph["mag"], "k-", lw=1, alpha=0.6,
            label="JPL predicted V mag")
    colors = {"g": "tab:green", "r": "tab:red", "i": "tab:olive",
              "z": "tab:purple", "y": "tab:orange"}
    for f in sorted(df["filter"].unique()):
        sub = df[df["filter"] == f]
        ax.scatter(sub["mjd"], sub["mag"], c=colors.get(f, "k"),
                   s=18, alpha=0.85, label=f"PS1 {f}-band  ({len(sub)} det)")
    ax.invert_yaxis()
    ax.set_xlabel("MJD")
    ax.set_ylabel("apparent magnitude")
    ax.set_title(f"PS1 DR2 precovery of asteroid ({DESIGNATION}): "
                  f"{len(df)} detections recovered")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(alpha=0.3)
    out = f"ps1_recovery_{DESIGNATION}.png"
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    print(f"  saved {out}")


if __name__ == "__main__":
    main()
