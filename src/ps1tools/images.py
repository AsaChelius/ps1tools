"""Pan-STARRS stack image cutouts via the ps1images.stsci.edu CGI."""

from __future__ import annotations

from io import BytesIO

import numpy as np
import requests
from astropy.io import fits

CUTOUT_LIST_URL = "https://ps1images.stsci.edu/cgi-bin/ps1filenames.py"
CUTOUT_FITS_URL = "https://ps1images.stsci.edu/cgi-bin/fitscut.cgi"


def stack_filenames(
    ra: float, dec: float, *, filters: str = "grizy",
    timeout: int = 30,
) -> list[dict]:
    """Look up which stack files cover a position. Returns list of dicts with
    'filename', 'shortname', 'projcell', 'subcell', 'ra', 'dec', 'filter'."""
    r = requests.get(
        CUTOUT_LIST_URL,
        params={"ra": ra, "dec": dec, "filters": filters},
        timeout=timeout,
    )
    r.raise_for_status()
    lines = [ln for ln in r.text.splitlines() if ln.strip()]
    if len(lines) < 2:
        return []
    header = lines[0].split()
    return [dict(zip(header, ln.split())) for ln in lines[1:]]


def stack_cutout(
    ra: float, dec: float, *,
    size_pix: int = 240, filter: str = "i",
    timeout: int = 60,
) -> np.ndarray | None:
    """Return a 2D numpy array (FITS units, asinh-encoded) for one filter.

    Returns None if PS1 has no coverage at this position.
    """
    matches = [m for m in stack_filenames(ra, dec, filters=filter) if m]
    if not matches:
        return None
    fname = matches[0]["filename"]
    r = requests.get(
        CUTOUT_FITS_URL,
        params={
            "ra": ra, "dec": dec, "size": size_pix,
            "format": "fits", "red": fname,
        },
        timeout=timeout,
    )
    r.raise_for_status()
    if r.headers.get("Content-Type", "").startswith("text/"):
        return None
    with fits.open(BytesIO(r.content)) as hdul:
        for hdu in hdul:
            if hdu.is_image and hdu.data is not None:
                return hdu.data.astype(np.float32)
    return None


def asinh_to_linear(
    pixels: np.ndarray, header: fits.Header
) -> np.ndarray:
    """PS1 stack pixels are asinh-encoded. Decode using BSOFTEN/BOFFSET keys.

    Per PS1 DR2 caveats: linear = BOFFSET + 2*BSOFTEN*sinh(asinh_value*ln10/2.5)
    """
    bsoften = float(header.get("BSOFTEN", 0.0))
    boffset = float(header.get("BOFFSET", 0.0))
    if bsoften == 0:
        return pixels
    return boffset + 2.0 * bsoften * np.sinh(pixels * np.log(10) / 2.5)
