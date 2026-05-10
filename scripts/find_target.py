"""Brute-force scan candidate asteroids for any with bright PS1-era detections.

Computes ephemerides for each candidate over PS1's 3pi era (2010-mid-2014).
Reports candidates whose predicted magnitude ever falls below the PS1 single-
epoch limit (~r=21.5) AND whose predicted position is in the PS1 footprint.
"""

from __future__ import annotations

import numpy as np

from ps1tools.caveats import is_in_footprint
from ps1tools.ephemeris import ephemeris

# PS1 3pi era
START_MJD = 55197.0  # 2010-01-01
STOP_MJD = 56828.0   # 2014-07-21

# Numbered MBAs / NEOs / well-known objects across a broad number range.
# MBAs at opposition routinely hit V~16-19; NEOs swing wider.
CANDIDATES = (
    [str(n) for n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)]            # bright MBAs
  + [str(n) for n in range(100, 500, 50)]
  + [str(n) for n in range(500, 1000, 100)]
  + [str(n) for n in range(1000, 5000, 250)]
  + [str(n) for n in range(5000, 15000, 500)]
  + [str(n) for n in range(15000, 30000, 1000)]
  + ["433", "1862", "4179", "1685", "1620", "25143"]              # named NEOs
  + ["50000", "90377", "136199", "20000", "55636"]                # TNOs
)


def main() -> None:
    print(f"Scanning {len(CANDIDATES)} candidates over PS1 era ...")
    hits = []
    for d in CANDIDATES:
        try:
            eph = ephemeris(d, START_MJD, STOP_MJD, step_days=14.0)
        except Exception as e:
            print(f"  {d}: {type(e).__name__}")
            continue
        if "mag" not in eph.columns or eph["mag"].isna().all():
            continue
        in_fp = np.array([is_in_footprint(r, dec)
                           for r, dec in zip(eph["ra_deg"], eph["dec_deg"])])
        bright = (eph["mag"] < 21.5).to_numpy()
        good = in_fp & bright
        n_good = int(good.sum())
        if n_good == 0:
            continue
        sub = eph[good]
        print(
            f"HIT  {d:>8s}  n_bright_in_fp={n_good:>3d}  "
            f"mag {sub['mag'].min():.1f}-{sub['mag'].max():.1f}  "
            f"mjd {sub['mjd'].min():.0f}-{sub['mjd'].max():.0f}"
        )
        hits.append((d, n_good, float(sub["mag"].min())))

    print(f"\n{len(hits)} candidates with bright in-footprint epochs")


if __name__ == "__main__":
    main()
