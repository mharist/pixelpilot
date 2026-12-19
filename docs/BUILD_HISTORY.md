# Generalist Gaming Agent

Read HANDOFF.md for the current source hash, run results, and open tests. The following sections preserve the history and reproduction commands.

## Run the policy

Extract the competition dataset separately. From the dataset root with Python 3.11+, install numpy, scipy, pillow and playwright==1.60.0, then run playwright install chromium. Use the supplied kit for an offline browser installation. Tesseract on PATH enables optional menu recognition. Each command below uses the absolute path where you extracted this project.

```bash
GGA_HEADLESS=1 python -m gga.runner --game off_line --agent /absolute/project/agent.py --minutes .35 --out ./my_track_run --frames
GGA_HEADLESS=1 python -m gga.runner --games all --agent /absolute/project/agent.py --minutes 10 --out ./my_four_games
PYTHONPATH="$PWD:/absolute/project" python -m unittest discover -s /absolute/project/tests -v
```

## Run on Kaggle

Import GGA_Offline_Agent.ipynb into a competition notebook and attach the official competition dataset. Use the standard Python image with NumPy, SciPy and Pillow available. The cells locate the harness, write the exact tested agent source into /kaggle/working and unconditionally call the competition server. The agent requires no model weights. The hosted Save & Run All, placeholder parquet and scored submission still require verification on Kaggle.

## Read the evidence

Each episode.json records engine status and cadence. steps.jsonl logs the actual replies. final.jpg shows the last viewport. The evidence directories retain original runner paths as provenance. Only the final track replay video is bundled. All episodes use the public default seed. final_track and shared_candidate have the packaged source hash. shared_candidate contains three completed episodes from one shared instance. Its fourth recording was interrupted. final_track is a separate completed Off Line run. mpc records an earlier controller revision. The other three folders are the matched-duration Off Line controls. starter uses the dataset submission/agent.py. Local official scores are null. Read raw HUD values as game-specific observations. Comparisons against an equally long started-idle agent for the other three games, causal recovery trials and repeated full-length runs remain open.

## Follow the code

Agent.step handles feedback and game boundaries. parse_brief selects a skill using goal and control words. Agent.line predicts movement and plans over six short blocks. Agent.aim targets visible components. Agent.grid searches a small inferred map. Agent.construct tries visible mining targets and a build key. Agent.decide also holds menu and fallback exploration logic. Some skills embed assumptions about colors, keyboard mappings and object sizes from the practice games. Capture unfamiliar briefs and visual failures before broadening those assumptions.

## Overnight checkpoint, December 11–12

The release agent is now the adaptive grid revision with source hash prefix a5e3d93038307fcd. The sections above describe the archived first build. In the 33-second Blarglike tests, the original finished at floor 1, the revised planner at floor 2 and the release agent at floor 3 with 12 battery and one nutrient. The new agent uses feedback on its last grid step, recognizes stairs before excluding walls, and normalizes resolution and highlight thresholds. The three runs had different reply timing. Eight visual variants of one recorded scene returned the correct stair action on the release. A different runner salt produced the same visible opening on the old policy. Generalization across layouts remains unverified.

The matching cash control was $0 in Asteroid Capitalist versus the old active policy's $420. Cavebots ended with zero stone and 23 energy under start-only versus 11 stone and 4 energy under the old active policy. Survival at this short time was equal. Both games use the earlier active recording as the comparison. Only the grid policy and grid-specific image sizing changed in this release. The prior release is preserved under baselines/first_playable.py. Exact per-run hash, duration, cadence and action logs are under evidence/comparisons. The original evidence subdirectories refer to the prior build.

For an equal-duration pair from the extracted project, use the following. Supply an absolute project and dataset path. These QA helpers run outside the submission.

```bash
python qa/run_pair.py --dataset /absolute/dataset --game cavebots --minutes 10 --out /absolute/results/cavebots_pair
python qa/summarize.py /absolute/results/cavebots_pair/start_only /absolute/results/cavebots_pair/candidate
PYTHONPATH=/absolute/dataset python qa/grid_robustness.py
```

Further validation priorities are Core defeat time from video for paired full-length Cavebots runs, nutrient collection beyond floor 3, and a single shared-instance multi-game endurance run. If an execution is interrupted, inspect the episode summary, source hash and trace before reporting results. The local runner supplies no official score.
