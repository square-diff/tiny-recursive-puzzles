# tiny-recursive-puzzles

Tiny Recursive Models ([TRM](https://arxiv.org/abs/2510.04871)) against the simpler one-state loop of [STRM](https://arxiv.org/abs/2611.23677), trained on an M1 laptop (16 GB) with PyTorch + MPS: first on 6x6 Sudoku, then on chess mate-in-1 and mate-in-2.

Status: scaffold only. The plan and milestones are in [SPEC.md](SPEC.md).

```bash
uv sync
uv run pytest
uv run ruff check .
```
