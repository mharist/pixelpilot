# PixelPilot

A generalist gaming agent for the Kaggle **Generalist Gaming Agent** competition.
One agent plays 32 real-time games for 10 minutes each, seeing only pixels and a short
text brief, deciding every 200 ms, offline on CPU. Only 4 games are visible
(Off Line, Blarglike, Cavebots, Asteroid Capitalist); the other 28 are hidden, so
generalisation matters more than polishing the four.

## Status
- `agent.py` is **v3d** (v2 + generic layer + perception pilot + fixes from two held-out sets) (hand-written pixel policy, no learned weights).
- `releases/v1_frozen/` is the untouched GPT-era release for comparison (sha256 in `SHA256`).
- Synthetic transfer baseline: held-out games (the honest number): v1 0.07-0.09, generic layer v3a 0.14-0.17, pilot v3b/v3c 0.12-0.17; development games read higher (0.60-0.67) (`docs/SYNTH_BASELINE.md`).
- Next: Kaggle measurements (`docs/KAGGLE_CHECKLIST.md`), then robustness; more synthetic games have diminishing value and synthetic test games for other genres. See `ROADMAP.md`.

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
| `scripts/` | Helpers (`short_run.sh`, `bundle_update.sh`, `rebuild_notebook.py`, `kaggle_probe.py`) |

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
