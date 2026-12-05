import chess
import torch


def test_mps_runs_a_matmul():
    assert torch.backends.mps.is_available()
    x = torch.ones(4, 4, device="mps")
    assert (x @ x).sum().item() == 64


def test_python_chess_sees_a_mate():
    board = chess.Board("6k1/5ppp/8/8/8/8/8/R6K w - - 0 1")
    board.push_san("Ra8")
    assert board.is_checkmate()
