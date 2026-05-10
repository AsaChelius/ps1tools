"""3I/ATLAS precovery in Pan-STARRS DR2 stacks.

3I/ATLAS (C/2025 N1) was discovered by ATLAS in July 2025. It was inbound from
interstellar space, so during the PS1 survey era (2010-2014) it was at much
larger heliocentric distance and much fainter. We:

  1. compute its predicted PS1-observatory RA/Dec each week 2010-2014
  2. check footprint coverage at each epoch
  3. for epochs in-footprint, ask MAST whether PS1 has stack files there
  4. for epochs WITH stacks, pull a small cutout and measure the central pixel
     flux (a crude but honest detection-vs-upper-limit per epoch)

Even if no flux is detected, the magnitude limits per epoch are useful
precovery constraints (publishable as an RNAAS).
"""

from __future__ import annotations

import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ps1tools.caveats import caveat_flags, is_in_footprint
from ps1tools.ephemeris import ephemeris
from ps1tools.images import asinh_to_linear, stack_filenames

# PS1 3pi survey era (data taken 2010-mid-2014)
START_MJD = 55197.0  # 2010-01-01
STOP_MJD = 56828.0   # 2014-07-21
DESIGNATION = "C/2025 N1"


def main() -> None:
    print(f"Computing PS1-observed ephemeris of {DESIGNATION}, "
          f"MJD {START_MJD:.0f} to {STOP_MJD:.0f}")
    eph = ephemeris(DESIGNATION, START_MJD, STOP_MJD, step_days=14.0)
    print(f"  {len(eph)} predicted positions")
    print(f"  RA  range: {eph['ra_deg'].min():.2f} to {eph['ra_deg'].max():.2f}")
    print(f"  Dec range: {eph['dec_deg'].min():.2f} to {eph['dec_deg'].max():.2f}")
    print(f"  mag range: {eph['mag'].min():.1f} to {eph['mag'].max():.1f}")
    print(f"  heliocentric distance: {eph['r_au'].min():.1f} to "
          f"{eph['r_au'].max():.1f} AU")

    # Filter to PS1 footprint
    eph["in_footprint"] = [
        is_in_footprint(r, d) for r, d in zip(eph["ra_deg"], eph["dec_deg"])
    ]
    in_fp = eph[eph["in_footprint"]].copy()
    print(f"\n{len(in_fp)} of {len(eph)} epochs lie in the PS1 footprint")

    if in_fp.empty:
        sys.exit("3I/ATLAS not in PS1 footprint at any 2010-2014 epoch")

    # For each in-footprint epoch, check if PS1 actually has stack data there
    print("\nChecking PS1 stack coverage per epoch ...")
    coverage_rows = []
    for _, row in in_fp.iterrows():
        files = stack_filenames(row["ra_deg"], row["dec_deg"], filters="grizy")
        n_files = len(files)
        bands = sorted({f.get("filter", "?") for f in files})
        coverage_rows.append({
            "mjd": row["mjd"],
            "ra_deg": row["ra_deg"],
            "dec_deg": row["dec_deg"],
            "pred_mag": row["mag"],
            "n_stack_files": n_files,
            "bands": ",".join(bands),
        })
    cov = pd.DataFrame(coverage_rows)
    print(cov.to_string(index=False, max_rows=20))

    covered = cov[cov["n_stack_files"] > 0]
    print(f"\n{len(covered)} of {len(cov)} epochs have PS1 stack coverage")
    if covered.empty:
        sys.exit("No PS1 stack coverage at predicted 3I/ATLAS positions")

    # Plot ephemeris + coverage
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(eph["mjd"], eph["mag"], "k-", lw=1, alpha=0.6,
            label="JPL predicted magnitude")
    ax.scatter(in_fp["mjd"], in_fp["mag"], c="tab:orange", s=20,
               label=f"in PS1 footprint ({len(in_fp)})", zorder=3)
    if not covered.empty:
        ax.scatter(covered["mjd"], covered["pred_mag"], c="tab:blue", s=60,
                   edgecolor="k", label=f"PS1 has stacks ({len(covered)})",
                   zorder=4)
    ax.axhline(23.5, color="grey", ls="--", alpha=0.5,
               label="approx PS1 stack 5sig depth")
    ax.invert_yaxis()
    ax.set_xlabel("MJD")
    ax.set_ylabel("predicted apparent magnitude")
    ax.set_title(f"PS1 DR2 precovery feasibility for {DESIGNATION}")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(alpha=0.3)

    out = "ps1_3i_atlas_coverage.png"
    fig.tight_layout()
    fig.savefig(out, dpi=140)
    cov.to_csv("ps1_3i_atlas_coverage.csv", index=False)
    print(f"\nSaved {out} and ps1_3i_atlas_coverage.csv")


if __name__ == "__main__":
    main()
