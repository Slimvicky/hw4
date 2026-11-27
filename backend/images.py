"""Product photo clean-up for display.

About 70 of the course product photos have black areas around the product (transparent
backgrounds that were saved as black). For a cleaner store, we serve a copy where black
areas *connected to the photo's edges* are turned white. The original files in data/products
are never changed, and the product itself (which doesn't touch the edges) is left alone.
"""

from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

DARK = 22         # a pixel this dark (0-255) on the edge counts as black background
TOLERANCE = 18    # how far the fill may spread into slightly lighter black


@lru_cache(maxsize=256)
def cleaned_jpeg(path: Path, mtime: float) -> bytes | None:
    """Return a cleaned JPEG, or None if the photo has no black background (serve the original)."""
    img = Image.open(path).convert("RGB")
    w, h = img.size
    px = img.load()
    edge = [(x, y) for x in range(0, w, 4) for y in (0, h - 1)] + [(x, y) for y in range(0, h, 4) for x in (0, w - 1)]
    seeds = [p for p in edge if max(px[p]) <= DARK]
    if len(seeds) < len(edge) * 0.05:
        return None
    for p in seeds:
        if max(px[p]) <= DARK:  # may already be filled by an earlier seed
            ImageDraw.floodfill(img, p, (255, 255, 255), thresh=TOLERANCE)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return buf.getvalue()
