import io
from pathlib import Path

import chess
import chess.pgn
from PIL import Image, ImageDraw, ImageFont

from .board_lichess import fetch_board_image_from_lichess

# --- Reels / Shorts format ---
W, H = 1080, 1920

# Layout tuning (change these freely)
PAD = 48
BOARD = 1040               # big board for mobile
TOP_TITLE_H = 120
PANEL_BG = (22, 26, 31, 255)
BG = (15, 18, 22, 255)

FPS = 30
SECONDS_PER_MOVE = 0.8
MAX_PLIES = 24

OUT_FRAMES = Path("out/reel_frames")
OUT_VIDEO = Path("out/reel_test.mp4")

PGN = r"""
[Event "Paris"]
[Site "Paris FRA"]
[Date "1858.??.??"]
[White "Paul Morphy"]
[Black "Duke Karl / Count Isouard"]
[Result "1-0"]

1.e4 e5 2.Nf3 d6 3.d4 Bg4 4.dxe5 Bxf3 5.Qxf3 dxe5 6.Bc4 Nf6
7.Qb3 Qe7 8.Nc3 c6 9.Bg5 b5 10.Nxb5 cxb5 11.Bxb5+ Nbd7
12.O-O-O Rd8 13.Rxd7 Rxd7 14.Rd1 Qe6 15.Bxd7+ Nxd7
16.Qb8+ Nxb8 17.Rd8#
"""

def font(px: int):
    # simple fallback, works everywhere
    return ImageFont.load_default()

def draw_eval_bar(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, cp_white: int | None):
    # Horizontal eval bar (better for vertical layout)
    draw.rounded_rectangle([x, y, x+w, y+h], radius=14, fill=(10,12,14,255))
    mid = x + w//2
    draw.line([mid, y, mid, y+h], fill=(120,120,120,255), width=2)

    if cp_white is None:
        return

    clamped = max(-600, min(600, cp_white))
    adv = int(abs(clamped)/600 * (w//2))
    if clamped >= 0:
        draw.rounded_rectangle([mid, y, mid+adv, y+h], radius=14, fill=(230,230,230,255))
    else:
        draw.rounded_rectangle([mid-adv, y, mid, y+h], radius=14, fill=(90,90,90,255))

def render_reel_frame(title: str, board: chess.Board, move_text: str, last_moves: list[str], cp: int | None):
    img = Image.new("RGBA", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # Title area
    draw.text((PAD, PAD), title, fill=(240,240,240,255), font=font(28))
    draw.text((PAD, PAD+42), move_text, fill=(210,210,210,255), font=font(20))

    # Board (centered)
    bx = (W - BOARD)//2
    by = PAD + TOP_TITLE_H
    board_img = fetch_board_image_from_lichess(
        board.fen(),
        cache_dir="data/cache/lichess_boards",
        orientation="white",
        theme="brown",
        piece="cburnett",
    ).resize((BOARD, BOARD))
    img.alpha_composite(board_img, (bx, by))

    # Panel under board
    panel_y = by + BOARD + PAD
    panel_h = H - panel_y - PAD
    draw.rounded_rectangle([PAD, panel_y, W-PAD, panel_y+panel_h], radius=28, fill=PANEL_BG)

    # Eval
    eval_y = panel_y + 28
    draw.text((PAD+28, eval_y), "Engine Eval", fill=(200,200,200,255), font=font(20))
    bar_x = PAD+28
    bar_y = eval_y + 36
    bar_w = W - (PAD*2 + 56)
    bar_h = 42
    draw_eval_bar(draw, bar_x, bar_y, bar_w, bar_h, cp)

    eval_text = "Mate" if cp is None else f"{cp/100:+.2f}"
    if abs(cp) > 250:
        draw.text(
            (PAD+28, bar_y+90),
            "POSITION TURNING POINT!",
            fill=(255,210,80,255),
            font=font(24),
        )
    draw.text((PAD+28, bar_y+44), f"Eval: {eval_text}", fill=(220,220,220,255), font=font(20))

    return img

def main():
    OUT_FRAMES.mkdir(parents=True, exist_ok=True)

    game = chess.pgn.read_game(io.StringIO(PGN))
    title = f"{game.headers.get('White')} vs {game.headers.get('Black')} ({game.headers.get('Date')})"

    board = game.board()
    node = game
    ply = 0
    last_moves = []

    # For now: fake eval that trends upward, we wire real Stockfish next step
    cp = 0

    while node.variations and ply < MAX_PLIES:
        node = node.variations[0]
        move = node.move
        san = board.san(move)
        board.push(move)
        ply += 1

        last_moves.append(f"{ply:02d}. {san}")
        cp = min(600, cp + 25)

        frame = render_reel_frame(
            title=title,
            board=board,
            move_text=f"Move {ply}: {san}",
            last_moves=last_moves,
            cp=cp,
        )

        frame_path = OUT_FRAMES / f"frame_{ply:05d}.png"
        frame.convert("RGB").save(frame_path, quality=95)
        print("Wrote", frame_path)

if __name__ == "__main__":
    main()