# SPEC: Tiny recursive models on 6x6 Sudoku, then chess mates

## Idea

A Tiny Recursive Model (TRM) is a ~5M-parameter network that solves a puzzle by running itself many times: it keeps a draft answer and a scratch state, and each pass refines both. It is trained on input grid → solved grid pairs, with a loss after every refinement segment ("deep supervision").

STRM (Nov 2026) claims the same thing works with a simpler loop: one state instead of two, updated as a moving average with a different rate per channel, and it claims better accuracy at equal size and compute.

We implement both, compare them at laptop scale on 6x6 Sudoku (where we know it should work), then ask an open question: does either one solve chess mate-in-1 and mate-in-2?

## Papers

- TRM: Jolicoeur-Martineau 2025, *Less is More: Recursive Reasoning with Tiny Networks*, arXiv:2510.04871. Official code exists.
- STRM: Glass, Zhang, Swoboda 2026, *Simpler Tiny Recursive Models*, arXiv:2611.23677. **No code released**; implement from Sec. 3 (Eq. 1-3, Alg. 1-2).

Before milestone 2, pull from the papers and the TRM repo (don't quote from memory) into `PAPER_NOTES.md`:
- TRM: hidden size, layers, recursion counts (n, T), N_sup, how many calls get gradients, halting loss, weight EMA, optimizer, lr, weight decay, batch size, the MLP variant used for Sudoku.
- STRM: the per-channel rate formula, the slow-channel readout cutoff R, rate jitter J, K and G. Sections 4.4-4.6 and the ablation table were not read when this spec was written.
- Lichess puzzle CSV format and licence (believed: CC0; first move in `Moves` is the opponent's setup move).

Neither paper reports 6x6 Sudoku or chess. Every result here is "our TRM vs our STRM"; the only paper comparison is the direction of the gap. Each deviation is listed in the teardown.

## Setup

- PyTorch on MPS, M1 16 GB. `uv`, `pytest`, `ruff`, same layout as gpt2-sae.
- Both models share everything except the recursion loop: same embedding, same 2-layer block, same heads, same optimizer, same data, same number of network calls per segment.
- Dependencies: `torch`, `numpy`, `python-chess` (chess legality and mate checks only).

## 1. `sudoku.py`: 6x6 data

- Generate full 6x6 grids (2x3 boxes), then remove clues one at a time while a backtracking solver still finds exactly one solution. Fewest-clue puzzles are the hard set.
- Train: 1,000 puzzles (mirrors the paper's small-data setting), augmented on the fly by digit relabelling and the row/column/band swaps that keep the grid valid.
- Test: 10,000 puzzles with solutions not in the training set.
- Tokens: 0 = blank, 1-6. Sequence length 36.

## 2. `model.py`, `train.py`: TRM and STRM

- `--loop trm`: two states (answer y, latent z), nested loop, per the paper.
- `--loop strm`: one state s, `s <- (1-a)*s + a*f(norm(s)+x)` with per-channel rates a, heads read slow channels only, rate jitter in training.
- Shared: deep supervision over N_sup segments, gradients only through the last calls of each segment, halting head, weight EMA for eval.
- JSONL log per eval: step, loss, cell accuracy, puzzle accuracy, mean halting step.

## 3. Checks

| Metric | Meaning | Target on 6x6 |
|---|---|---|
| Puzzle accuracy | Whole grid correct on held-out puzzles | TRM > 90% |
| Cell accuracy | Share of blank cells filled correctly | reported |
| Accuracy vs refinement segments at test time | Does more recursion help | rises, then flattens |
| One-pass baseline | Same network, no recursion | clearly below TRM |
| Final vs best checkpoint | STRM claims TRM decays late in training | reported for both |

The one-pass baseline is the test that 6x6 is hard enough. If it also scores > 90%, the task is too easy: use fewer clues or move to 9x9 before comparing loops.

## 4. `chess_data.py`: mate-in-1 and mate-in-2

- Source: Lichess puzzle database, themes `mateIn1` and `mateIn2`.
- Input: the 64 squares after the setup move, 13 tokens (empty + 12 pieces), board flipped so the side to move is always White.
- Target: the 64 squares after the solver's first move. Same grid-to-grid shape as Sudoku, so `model.py` is unchanged.
- Scoring with `python-chess`: decode the predicted board to a legal move. Mate-in-1 counts any legal move that is checkmate. Mate-in-2 counts only the puzzle's first move.
- Train-set size is a variable: 1,000 (paper regime) and 100,000.
- Shortcut: castling rights and en passant are not encoded; puzzles whose solution needs them are dropped and counted.

## 5. Chess checks

| Metric | Meaning |
|---|---|
| Solve rate by mate depth | Mate-in-1 vs mate-in-2, each model |
| Legal-move rate | How often the output is a legal move at all |
| Solve rate vs refinement segments | Does recursion help more on mate-in-2 than mate-in-1 |
| Solve rate by Lichess rating bucket | Where it breaks |
| One-pass baseline | Same network, no recursion |

No target. A prior student project reported that TRM does not predict chess moves well, so "solves mate-in-1, fails mate-in-2" or "fails both" are valid results if the Sudoku milestones passed with the same code.

## Milestones

1. Sudoku generator and solver, tested. Time one training step of each loop on MPS and fix the step budget from it (target: a full 6x6 run in under an hour).
2. TRM reaches > 90% puzzle accuracy on 6x6, and the one-pass baseline does not.
3. STRM implemented. A test confirms both loops make the same number of network calls and have the same parameter count.
4. Comparison: 3 seeds each, same budget. Report best and final checkpoint, and accuracy vs test-time segments.
5. Chess data pipeline and scorer, tested against `python-chess` on known mates.
6. Chess runs: both loops, mate-in-1 then mate-in-2, at both train-set sizes.
7. `TEARDOWN.md`: what matched STRM's claims, what didn't and why, all deviations, the chess result. Weights and logs to Hugging Face.

## Out of scope for v1

9x9 Sudoku-Extreme, mazes, ARC, playing full games, mate-in-3 or deeper, the attention variant of TRM, the Windows PC.

## v2 candidates

- One reduced-budget 9x9 Sudoku-Extreme run per loop, for a number that sits next to the papers'.
- STRM's ablations (single rate, no averaging) on 6x6.
- Long runs on the PC under Linux + ROCm if the M1 budget can't separate the loops.
