import io
import chess
import chess.pgn
import chess.engine

STOCKFISH = r"C:\tools\Stockfish\stockfish-windows-x86-64-avx2.exe"  # change if different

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

def score_to_white_cp(score: chess.engine.PovScore):
    s = score.white()
    if s.is_mate():
        return None, s.mate()
    return int(s.score(mate_score=100000)), None

game = chess.pgn.read_game(io.StringIO(PGN))
board = game.board()

engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH)
try:
    ply = 0
    prev_cp = None

    node = game
    while node.variations:
        node = node.variations[0]
        move = node.move
        san = board.san(move)
        board.push(move)
        ply += 1

        info = engine.analyse(board, chess.engine.Limit(depth=12))
        cp, mate = score_to_white_cp(info["score"])
        swing = None if (cp is None or prev_cp is None) else (cp - prev_cp)

        print(f"{ply:02d} {san:8}  eval_white={('M'+str(mate)) if mate is not None else cp}  swing={swing}")
        prev_cp = cp
finally:
    engine.quit()