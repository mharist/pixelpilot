# Changelog

## drex-pruned (2026-12-23)
- drex/agent_cell.py + scripts/build_drex_pruned.py: host Drex Max starter with options pruned per game from the brief
  (38 instead of 255 in keyboard games on the sample briefs; mouse games keep the 15x13 grid) and no reply padding.
- Checked with a stand-in model on real Off Line (99 decisions, 0 refused). Speed and score NOT yet measured on the GPU.

## experiment (2026-12-23) - hybrid reflex + Drex Max (not in the submission)
- reward.py (Tesseract score reader), hybrid.py (policy selector), synth/sim_drex.py, synth/run_hybrid.py, tests/test_hybrid.py.
- Finding: a naive per-game bandit protects against a bad model but does not reliably exploit a good one. See docs/HYBRID_EXPERIMENT.md.

## v3d (2026-12-19) - fixes from held-out set C
- Long-jump track matching, clean key attribution, hold-fire, object-based click targets with decoy learning,
  screen-exit is not consumption. Set C held-out: v3c 0.14 (v3a 0.17, v1 0.07); after fixes C 0.25 (dev), B 0.34, A 0.60.
- scripts/kaggle_probe.py, docs/KAGGLE_CHECKLIST.md, scripts/rebuild_notebook.py. 32/32 tests.

## v3c (2026-12-19) - fixes from held-out set B
- Parse 'Press R after ... try again'; one game over per episode; rotate Space/Enter/R/click when no restart key is known.
- Policy choice by consumed-minus-game-overs per minute; explore unvisited ground when no target; big moving things are obstacles.
- Held-out transfer of v3b was 0.17 (v1 0.09). After fixes B 0.29 (now dev data), A ~0.60-0.65. 32/32 tests.

## v3b (2026-12-19) - generic perception pilot
- Blob tracker, avatar identification, learned controls, contact learning (good/deadly), avoid-vs-intercept
  bandit, BFS path planning over walkable colours, single-key jump timing. Fallback path only.
- Synthetic transfer 0.33 -> 0.67 (3 seeds, 1 game-min). 31/31 tests. Specialists unchanged on real games.

## v3a (2026-12-19) - generic layer, part 1
- Brief reader: any 'press X to launch/serve/start', 'and again', same-sentence verbs, WASD / 'W and S' / left-right arrows.
- Explore fallback: restart or start key when the screen freezes for 8 decisions; periodic start-key reminder.
- Specialist skills untouched. Synthetic transfer 0.22 -> 0.33 (3 seeds, 1 game-min). 22/22 tests.

## synth harness (2026-12-19)
- 8 synthetic games, protocol-faithful harness, idle/random/oracle references, `--no-ocr`.
- Baseline transfer score for v1 and v2: 0.22 (5 of 8 games at 0).

## v2 candidate (2026-12-19)
- Flower detour in grid skill (Blarglike): a flower within 5 steps outranks adjacent stairs.
- Stall recovery: restart after 3 failed directions + margin text + explicit restart key.
- Menu context: only click menu buttons on dark menu screens (Cavebots).
- Brief-grounded build key instead of a hard-coded Q.
- Evidence: Blarglike 30 game-s same board v1=6, v2=12 (n=1); Off Line 162 (n=1); 14/14 tests.

## v1 frozen (GPT phase)
- Four hand-coded skills (line, grid, aim, construct) plus a generic fallback.
