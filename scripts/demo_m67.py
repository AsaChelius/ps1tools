"""ps1tools end-to-end demo on M67.

Quick demonstration of the four things ps1tools fixes:
  - cone search via the anonymous DR2 catalog API
  - per-epoch lightcurve assembly via the detection table (with bad-flag note)
  - stack-image cutout with asinh decompression handled
  - caveat detection on a polar position

M67 is a ~4 Gyr open cluster, photometrically well-behaved, in the PS1
footprint at (RA, Dec) ~ (132.83, +11.80).
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from ps1tools.catalogs import cone_search, detections_for_object
from ps1tools.caveats import caveat_flags
from ps1tools.images import asinh_to_linear, stack_cutout

RA, DEC = 132.825, 11.800  # M67 cluster center


def main() -> None:
    print("== ps1tools demo on M67 ==\n")

    # 1. Cone search the mean catalog
    cols = ["objID", "raMean", "decMean",
            "gMeanPSFMag", "rMeanPSFMag", "iMeanPSFMag",
            "zMeanPSFMag", "yMeanPSFMag", "nDetections"]
    print("(1) cone search (mean) ...")
    df = cone_search(RA, DEC, 60.0, table="mean", columns=cols)
    print(f"    {len(df)} objects within 60 arcsec")
    has_phot = df[(df["iMeanPSFMag"] > 0) & (df["iMeanPSFMag"] < 25)]
    print(f"    {len(has_phot)} with valid i-band photometry")

    # 2. lightcurve for a bright cluster member
    if len(has_phot) > 0:
        target = has_phot.sort_values("iMeanPSFMag").iloc[0]
        oid = int(target["objID"])
        print(f"\n(2) lightcurve for objID={oid}, "
              f"i={target['iMeanPSFMag']:.2f} ...")
        det = detections_for_object(oid)
        print(f"    {len(det)} detections across all bands")
        if len(det):
            cols_present = [c for c in ("filterID", "filter", "obsTime",
                                          "psfFlux", "psfFluxErr") if c in det.columns]
            print(f"    columns present: {cols_present}")

    # 3. Stack cutout
    print("\n(3) stack cutout in i band ...")
    cutout = stack_cutout(RA, DEC, size_pix=240, filter="i")
    if cutout is None:
        print("    no cutout returned")
    else:
        finite = np.isfinite(cutout)
        print(f"    cutout shape={cutout.shape}  "
              f"finite={100 * finite.sum() / cutout.size:.0f}%")
        print(f"    min={np.nanmin(cutout):.1f}  "
              f"max={np.nanmax(cutout):.1f}  "
              f"median={np.nanmedian(cutout):.1f}")

        fig, ax = plt.subplots(figsize=(6, 6))
        from astropy.visualization import ImageNormalize, ZScaleInterval
        ax.imshow(cutout, cmap="gray",
                  norm=ImageNormalize(cutout, interval=ZScaleInterval()),
                  origin="lower")
        ax.set_title("M67 cluster center, PS1 stack i-band, 1' field",
                     fontsize=11)
        ax.set_xticks([]); ax.set_yticks([])
        fig.tight_layout()
        fig.savefig("ps1_m67_cutout.png", dpi=140)
        print(f"    saved ps1_m67_cutout.png")

    # 4. Caveat detection
    print("\n(4) caveat checks ...")
    for ra, dec, label in (
        (RA, DEC, "M67"),
        (12.0, 88.0, "polar zone"),
        (5.0, -28.0, "missing-strip region"),
        (5.0, -35.0, "south of footprint"),
    ):
        flags = caveat_flags(ra, dec)
        print(f"    {label:>22s} ({ra:.1f}, {dec:.1f}): "
              f"{flags if flags else '[clean]'}")


if __name__ == "__main__":
    main()
