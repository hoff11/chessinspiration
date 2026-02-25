import os
import requests

# Lichess piece set (PNGs)
BASE = "https://lichess1.org/assets/piece/cburnett/"

FILES = {
    "wK.png": "wK.png",
    "wQ.png": "wQ.png",
    "wR.png": "wR.png",
    "wB.png": "wB.png",
    "wN.png": "wN.png",
    "wP.png": "wP.png",
    "bK.png": "bK.png",
    "bQ.png": "bQ.png",
    "bR.png": "bR.png",
    "bB.png": "bB.png",
    "bN.png": "bN.png",
    "bP.png": "bP.png",
}

OUT_DIR = os.path.join("assets", "pieces", "cburnett")
os.makedirs(OUT_DIR, exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": "ChessInspirationBot/1.0 (piece downloader)"
})

for out_name, remote_name in FILES.items():
    url = BASE + remote_name
    out_path = os.path.join(OUT_DIR, out_name)
    print("Downloading", url)
    r = session.get(url, timeout=30)
    r.raise_for_status()
    with open(out_path, "wb") as f:
        f.write(r.content)

print("Done. Wrote pieces to:", OUT_DIR)
