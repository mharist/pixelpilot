# Hybrid agent experiment (reflex policy + Drex Max, chosen per game by on-screen score) - 2026-12-23

Status: EXPERIMENTAL. Not in the submission notebook. Code: `reward.py`, `hybrid.py`, `synth/sim_drex.py`, `synth/run_hybrid.py`.

## Idea
Run our fast reflex agent and the host's Drex Max decision model (one decision about every 1.04 s on the notebook GPU; measured from
the starter run: median 1.04 s, slowest 3.39 s, 0 refused). Read the on-screen score with Tesseract in a background thread, try
each policy in 25 s blocks, keep the one that raises the score faster.

## What was built and works (tested here with stand-in models, since the sandbox has no GPU or Drex weights)
- Tesseract reader: reads number-like words with their label and position; keeps series that behave like a score (appear steadily,
  mostly rise); reports "no reliable score" when nothing progresses. On real HUD frames: Off Line (178) and Blarglike ("Score: 12")
  read correctly, Cavebots partly, Asteroid Capitalist garbled (stylised font); 0.1-2 s per call, so it runs off the decision path.
- Model runs in a worker thread (never blocks a decision); if the model is missing or crashes the agent is the reflex agent.

## What the stand-in tests showed (important)
| game, length | reflex alone | strong model alone | hybrid (reflex + strong model) | hybrid (reflex + useless model) |
|---|---|---|---|---|
| breakout, 3 min | 26 | 15 | 19 | 25 |
| moles, 3 min | 26 | 84 | 28 | 15 |
| moles, 10 min | 47 | 256 | 28 | - |

- The hybrid protects against a useless model (breakout: 25 vs 26) but does NOT reliably exploit a good one (moles: 28 vs 256), and can
  finish below both parts.
- Causes: (1) blocks of 25 s give a noisy rate; (2) switching has hidden costs: where a death resets the run, a harmful policy wipes out
  progress the good policy built; (3) re-testing the worse policy keeps costing; (4) a "best score" HUD field only moves on records
  (fixed: reward sums all score-like fields); (5) dead time counts as zero (fixed: rate per active second, adjacent-block pairs).

## Decision rule (do not build on the hybrid before this)
Submit the baselines first and compare real public scores: Drex starter, our reflex agent, Gemma starter.
- If one policy clearly dominates the other: use that one alone and improve it (speed, obs.frames, restart handling). No bandit.
- Only if they win on different kinds of games is a per-game selector worth its exploration cost, and then it needs longer blocks,
  a switch-cost guard (never switch while a run is going well) and much less re-testing.
