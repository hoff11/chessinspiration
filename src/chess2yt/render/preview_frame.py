import io
from pathlib import Path
from dataclasses import dataclass

import chess
import chess.pgn
from PIL import Image, ImageDraw, ImageFont
from .board_lichess import fetch_board_image_from_lichess

# --- Config you can tweak ---
OUT_W, OUT_H = 1920, 1080
BOARD_SIZE = 900
MARGIN = 60
PANEL_W = OUT_W - (MARGIN * 3 + BOARD_SIZE)
BG = (15, 18, 22, 255)
PANEL_BG = (22, 26, 31, 255)

# If you don't have fonts yet, we'll fall back safely.
FONT_PATH = None  # e.g. r"assets\fonts\Inter-Regular.ttf"


@dataclass
class PanelData:
    title: str
    eval_text: str
    eval_cp: int | None
    moves_last: list[str]
    annotation: str | None


PGN = r"""
[Event "Paris"]
[Site "Paris FRA"]
[Date "1858.??.??"]
[Round "?"]
[White "Paul Morphy"]
[Black "Duke Karl / Count Isouard"]
[Result "1-0"]

1.e4 e5 2.Nf3 d6 3.d4 Bg4 4.dxe5 Bxf3 5.Qxf3 dxe5 6.Bc4 Nf6
7.Qb3 Qe7 8.Nc3 c6 9.Bg5 b5 10.Nxb5 cxb5 11.Bxb5+ Nbd7
12.O-O-O Rd8 13.Rxd7 Rxd7 14.Rd1 Qe6 15.Bxd7+ Nxd7
16.Qb8+ Nxb8 17.Rd8#
"""

def load_font(px: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if FONT_PATH and Path(FONT_PATH).exists():
        return ImageFont.truetype(FONT_PATH, px)
    # fallback
    return ImageFont.load_default()


def draw_eval_bar(draw: ImageDraw.ImageDraw, x: int, y: int, h: int, cp_white: int | None):
    # A simple vertical bar: top = White advantage, bottom = Black advantage
    w = 36
    draw.rectangle([x, y, x + w, y + h], fill=(10, 12, 14, 255))
    # clamp eval to +/- 600cp for display
    if cp_white is None:
        # mate/unknown -> show neutral
        fill_h = h // 2
    else:
        clamped = max(-600, min(600, cp_white))
        # map [-600, 600] to [h, 0] for white fill from middle
        mid = y + h // 2
        # proportion of advantage
        adv = int((abs(clamped) / 600) * (h // 2))
        if clamped >= 0:
            # white fill upwards from mid
            top = mid - adv
            draw.rectangle([x, top, x + w, mid], fill=(230, 230, 230, 255))
        else:
            # black fill downwards from mid
            bottom = mid + adv
            draw.rectangle([x, mid, x + w, bottom], fill=(90, 90, 90, 255))

    # mid line
    mid = y + h // 2
    draw.line([x, mid, x + w, mid], fill=(120, 120, 120, 255), width=2)


def render_preview(output_path: str = r"out\preview.png"):
    game = chess.pgn.read_game(io.StringIO(PGN))
    board = game.board()

    # Choose a preview ply near the interesting moment (ply 29 in your output was dramatic)
    target_ply = 29

    node = game
    last_move = None
    ply = 0
    san_moves = []
    while node.variations and ply < target_ply:
        node = node.variations[0]
        mv = node.move
        san = board.san(mv)
        board.push(mv)
        ply += 1
        last_move = mv
        san_moves.append(f"{ply}. {san}")

    # Panel mock data (we’ll wire real eval/annotations next step)
    panel = PanelData(
        title=f"{game.headers.get('White')} vs {game.headers.get('Black')} ({game.headers.get('Date')})",
        eval_text="Eval: +2.30 (white)",
        eval_cp=230,
        moves_last=san_moves[-12:],
        annotation="KEY MOMENT: big swing detected"
    )

    # Base canvas
    img = Image.new("RGBA", (OUT_W, OUT_H), BG)
    draw = ImageDraw.Draw(img)

    # Board (Lichess FEN export)
    board_img = fetch_board_image_from_lichess(
        board.fen(),
        cache_dir="data/cache/lichess_boards",
        orientation="white",
        theme="brown",
        piece="cburnett",
    ).resize((BOARD_SIZE, BOARD_SIZE))

    bx = MARGIN
    by = (OUT_H - BOARD_SIZE) // 2
    img.alpha_composite(board_img, (bx, by))

    # Panel background
    px = bx + BOARD_SIZE + MARGIN
    py = by
    panel_h = BOARD_SIZE
    draw.rounded_rectangle([px, py, px + PANEL_W, py + panel_h], radius=24, fill=PANEL_BG)

    # Fonts
    font_title = load_font(32)
    font_body = load_font(22)

    tx = px + 28
    ty = py + 22
    draw.text((tx, ty), panel.title, font=font_title, fill=(240, 240, 240, 255))
    ty += 54

    # Eval bar + text
    bar_x = px + 28
    bar_y = ty
    bar_h = 360
    draw_eval_bar(draw, bar_x, bar_y, bar_h, panel.eval_cp)

    draw.text((bar_x + 60, bar_y + 10), panel.eval_text, font=font_body, fill=(220, 220, 220, 255))
    if panel.annotation:
        draw.text((bar_x + 60, bar_y + 50), panel.annotation, font=font_body, fill=(255, 210, 80, 255))

    # Move list
    list_y = bar_y + bar_h + 28
    draw.text((tx, list_y), "Moves (latest):", font=font_body, fill=(200, 200, 200, 255))
    list_y += 34

    for m in panel.moves_last:
        draw.text((tx, list_y), m, font=font_body, fill=(210, 210, 210, 255))
        list_y += 26

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(output_path, quality=95)
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    render_preview()