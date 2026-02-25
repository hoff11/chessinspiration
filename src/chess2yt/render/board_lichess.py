from __future__ import annotations
import hashlib
import os
from pathlib import Path
from urllib.parse import quote_plus

import requests
from PIL import Image
import io


def _cache_path(cache_dir: str, key: str) -> str:
    Path(cache_dir).mkdir(parents=True, exist_ok=True)
    h = hashlib.sha1(key.encode("utf-8")).hexdigest()
    return os.path.join(cache_dir, f"{h}.gif")


def fetch_board_image_from_lichess(
    fen: str,
    *,
    cache_dir: str = "data/cache/lichess_boards",
    orientation: str = "white",
    theme: str = "brown",
    piece: str = "cburnett",
    session: requests.Session | None = None,
) -> Image.Image:
    """
    Fetch a board image for a given FEN from Lichess export endpoint, with disk cache.
    Returns a PIL Image (RGBA).
    """
    # Lichess export endpoint (documented in forum post as fen.gif?fen=...&piece=...)
    # Example: lichess1.org/export/fen.gif?fen=...&color=white&theme=brown&piece=cburnett
    params_key = f"{fen}|{orientation}|{theme}|{piece}"
    cp = _cache_path(cache_dir, params_key)

    if os.path.exists(cp):
        with Image.open(cp) as im:
            return im.convert("RGBA")

    s = session or requests.Session()
    url = (
        "https://lichess1.org/export/fen.gif"
        f"?fen={quote_plus(fen)}"
        f"&color={quote_plus(orientation)}"
        "&variant=standard"
        f"&theme={quote_plus(theme)}"
        f"&piece={quote_plus(piece)}"
    )

    r = s.get(url, timeout=30)
    r.raise_for_status()

    # Save raw gif to cache
    with open(cp, "wb") as f:
        f.write(r.content)

    with Image.open(io.BytesIO(r.content)) as im:
        return im.convert("RGBA")