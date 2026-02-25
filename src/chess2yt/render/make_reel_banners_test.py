import io
from pathlib import Path

import chess
import chess.pgn
from PIL import Image, ImageDraw, ImageFont

from .board_lichess import fetch_board_image_from_lichess

# =========================
# REELS / SHORTS (9:16)
# =========================
W, H = 1080, 1920
FPS = 30
SECONDS_PER_MOVE = 0.8
MAX_PLIES = 24

OUT_FRAMES = Path("out/reel_frames")
OUT_VIDEO = Path("out/reel_banners_test.mp4")

# Layout
PAD = 24
BANNER_H = 240                 # big banners fill space like your reference
BOARD = 1080 - PAD * 2         # full-width board (square)
BG = (10, 12, 16, 255)

# Banner colors (tune to your brand)
BANNER_TOP = (180, 95, 45, 255)     # warm orange
BANNER_BOT = (175, 40, 40, 255)     # red
TEXT_WHITE = (255, 255, 255, 255)
TEXT_BLACK = (10, 10, 10, 255)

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
    # portable fallback; later we can switch to a real TTF in assets/fonts
    return ImageFont.load_default()

def square_xy(square: chess.Square, origin_x: int, origin_y: int, sq: int):
    # Orientation is always "white" in our fetch_board_image_from_lichess
    file = chess.square_file(square)       # 0=a .. 7=h
    rank = chess.square_rank(square)       # 0=1 .. 7=8
    x = origin_x + file * sq
    y = origin_y + (7 - rank) * sq
    return x, y

def draw_square_outline(draw: ImageDraw.ImageDraw, x: int, y: int, sq: int, color, width: int = 6):
    # rectangle outline
    for i in range(width):
        draw.rectangle([x+i, y+i, x+sq-i, y+sq-i], outline=color)

def draw_eval_overlay(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, cp_white: int | None):
    """
    Small horizontal eval bar overlay.
    Center = equal, right = white advantage, left = black advantage
    """
    draw.rounded_rectangle([x, y, x+w, y+h], radius=10, fill=(0, 0, 0, 140))
    mid = x + w // 2
    draw.line([mid, y+2, mid, y+h-2], fill=(255, 255, 255, 120), width=2)

    if cp_white is None:
        draw.text((x + 10, y - 18), "Eval: Mate", fill=(255,255,255,230), font=font(18))
        return

    clamped = max(-600, min(600, cp_white))
    adv = int(abs(clamped) / 600 * (w // 2))

    if clamped >= 0:
        draw.rounded_rectangle([mid, y, mid+adv, y+h], radius=10, fill=(255,255,255,180))
    else:
        draw.rounded_rectangle([mid-adv, y, mid, y+h], radius=10, fill=(80,80,80,200))

    draw.text((x + 10, y - 18), f"Eval: {cp_white/100:+.2f}", fill=(255,255,255,230), font=font(18))

def render_frame(
    white_name: str,
    black_name: str,
    board: chess.Board,
    last_move: chess.Move | None,
    move_caption: str,
    cp_white: int | None,
):
    img = Image.new("RGBA", (W, H), BG)
    draw = ImageDraw.Draw(img)

    # --- BANNERS ---
    # Top banner = White player
    draw.rectangle([0, 0, W, BANNER_H], fill=BANNER_TOP)
    draw.text((PAD, 30), white_name, fill=TEXT_WHITE, font=font(42))
    draw.text((PAD, 90), "Playing White", fill=(255,255,255,230), font=font(22))

    # Bottom banner = Black player
    draw.rectangle([0, H - BANNER_H, W, H], fill=BANNER_BOT)
    draw.text((PAD, H - BANNER_H + 30), black_name, fill=TEXT_WHITE, font=font(42))
    draw.text((PAD, H - BANNER_H + 90), "Playing Black", fill=(255,255,255,230), font=font(22))

    # --- BOARD ---
    bx = PAD
    by = BANNER_H + PAD
    # Fit board exactly between banners (it’s already square and full-width)
    board_img = fetch_board_image_from_lichess(
        board.fen(),
        cache_dir="data/cache/lichess_boards",
        orientation="white",
        theme="brown",
        piece="cburnett",
    ).resize((BOARD, BOARD))

    img.alpha_composite(board_img, (bx, by))

    # --- LAST MOVE HIGHLIGHT (red square outlines) ---
    if last_move:
        sq = BOARD // 8
        fx, fy = square_xy(last_move.from_square, bx, by, sq)
        tx, ty = square_xy(last_move.to_square, bx, by, sq)
        draw_square_outline(draw, fx, fy, sq, color=(255, 40, 40, 255), width=6)
        draw_square_outline(draw, tx, ty, sq, color=(255, 40, 40, 255), width=6)

    # --- CAPTION OVERLAY ---
    # small caption between top banner and board (or on board)
    draw.rounded_rectangle([PAD, BANNER_H - 60, W - PAD, BANNER_H - 10], radius=18, fill=(0,0,0,140))
    draw.text((PAD + 16, BANNER_H - 52), move_caption, fill=(255,255,255,240), font=font(22))

    # --- EVAL OVERLAY (on board corner) ---
    draw_eval_overlay(draw, bx + 18, by + 18, w=360, h=28, cp_white=cp_white)

    return img

def main():
    OUT_FRAMES.mkdir(parents=True, exist_ok=True)

    game = chess.pgn.read_game(io.StringIO(PGN))
    white_name = game.headers.get("White", "White")
    black_name = game.headers.get("Black", "Black")

    board = game.board()
    node = game
    ply = 0

    # TEMP: mocked eval so you can see motion; next step we wire your Stockfish eval list
    cp = 0

    last_move = None
    while node.variations and ply < MAX_PLIES:
        node = node.variations[0]
        mv = node.move
        san = board.san(mv)
        board.push(mv)
        ply += 1
        last_move = mv

        # mock eval trend
        cp = max(-600, min(600, cp + (35 if ply % 2 == 0 else 10)))

        frame = render_frame(
            white_name=white_name,
            black_name=black_name,
            board=board,
            last_move=last_move,
            move_caption=f"Move {ply}: {san}",
            cp_white=cp,
        )

        frame_path = OUT_FRAMES / f"frame_{ply:05d}.png"
        frame.convert("RGB").save(frame_path, quality=95)
        print("Wrote", frame_path)

if __name__ == "__main__":
    main()