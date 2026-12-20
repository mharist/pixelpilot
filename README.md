# PixelPilot

A generalist gaming agent for the Kaggle **Generalist Gaming Agent** competition.
One agent plays 32 real-time games for 10 minutes each, seeing only pixels and a short
text brief, deciding every 200 ms, offline on CPU. Only 4 games are visible
(Off Line, Blarglike, Cavebots, Asteroid Capitalist); the other 28 are hidden, so
generalisation matters more than polishing the four.

## Status
- `agent.py` is **v3c** (v2 + generic layer + perception pilot + fixes from held-out games) (hand-written pixel policy, no learned weights).
- `releases/v1_frozen/` is the untouched GPT-era release for comparison (sha256 in `SHA256`).
- Synthetic transfer baseline: 0.22 for v2, 0.33 with v3a, 0.67 with the pilot v3b on development games, but only 0.17 on held-out games (v1: 0.09) (`docs/SYNTH_BASELINE.md`).
- Next: fresh held-out set C, snake, flappy-style tap control, hardware limits, soak tests and synthetic test games for other genres. See `ROADMAP.md`.

## Layout
| Path | What it is |
|---|---|
| `agent.py` | Current agent (also embedded in the notebook) |
| `GGA_Offline_Agent.ipynb` | Kaggle submission notebook; its write cell must equal `agent.py` |
| `releases/` | Frozen releases, one folder each |
| `tests/` | Unit tests (`python -m unittest discover -s tests`) |
| `qa/` | Scripts for matched runs, recovery, memory and switching checks |
| `experiments/` | Single-idea variants kept for reference |
| `docs/` | Spec and log, handoffs, v2 notes, learning journal |
| `evidence/` | Only the frames the tests need |
| `synth/` | Synthetic games (set A development, set B held out then used) + harness for transfer tests |
| `tools/offline_shim/` | Stdlib stand-in for FastAPI/uvicorn for machines without them |
| `scripts/` | Helpers (`short_run.sh`, `bundle_update.sh`) |

## Running
The competition kit (`generalist-gaming-agent.zip`) is **not** in this repo. Unzip it
next to the repo, then:

    scripts/short_run.sh blarglike 0.5      # 30 game-seconds, no video, fast
    python -m unittest discover -s tests    # 32 tests, ~45 s
    python -m synth.run --agent agent.py --minutes 1 --seeds 1,2,3 --refs   # transfer score, ~3 min

Without video recording, local runs are about 3x faster than the stock runner.
Chromium needs its executable bit: `chmod -R u+x kit/browsers` after unzipping.

## Rules of this repo
- Never edit a frozen release. Promote a new one into `releases/` instead.
- `agent.py` and the notebook change together; the parity test enforces it.
- Every claim in a commit message says how many runs it rests on.
