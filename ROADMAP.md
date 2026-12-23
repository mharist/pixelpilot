# Roadmap (deadline: start of March 2027, finish and test before)

1. Done: promote best experiments into v2 candidate.
2. Done: synthetic test games (8 genres) + baseline 0.22 mean.
3a. Done: generic opener, restart on frozen screen, wider control parsing (0.22 -> 0.33).
3b. Done: perception pilot (avatar, learned controls, contact learning, BFS, jump timing): 0.33 -> 0.67.
3c. Done: held-out set B scored once (v3b 0.17 vs v1 0.09); general fixes found by diagnosing it.
3d. Done: held-out set C scored once (v3c 0.14, v3a 0.17, v1 0.07); general fixes found by diagnosing it.
3e. Kaggle measurements (docs/KAGGLE_CHECKLIST.md): hardware probe, notebook run, 10-min soak, hosted score.
4. Check offline hardware limits, then test whether a small local model can help as a slow planner.
5. Soak tests (10 min per game) on Kaggle hardware; hosted run.
6. Freeze, tag, submit.

## Competition plan (2026-12-23)
The private leaderboard excludes the four sample games, so only generalisation to hidden games matters.
1. Baselines on the real leaderboard: Drex starter (run ok: 1.04 s/decision), our reflex agent, Gemma starter. One submission per day.
2. Decide from real scores: dominant policy -> improve it; complementary -> a careful selector (docs/HYBRID_EXPERIMENT.md).
3. Use what the starters ignore: obs.frames (4 frames per decision), obs.held, faster Drex replies (starter sleeps to 1.25 s).
4. Keep the repo private; deadline 2027-03-01.
