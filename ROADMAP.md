# Roadmap (deadline: start of March 2027, finish and test before)

1. Done: promote best experiments into v2 candidate.
2. Done: synthetic test games (8 genres) + baseline 0.22 mean.
3a. Done: generic opener, restart on frozen screen, wider control parsing (0.22 -> 0.33).
3b. Done: perception pilot (avatar, learned controls, contact learning, BFS, jump timing): 0.33 -> 0.67.
3c. Done: held-out set B scored once (v3b 0.17 vs v1 0.09); general fixes found by diagnosing it.
3d. Fresh held-out set C (score once), snake, flappy-style tap control, pointer-game pilot.
4. Check offline hardware limits, then test whether a small local model can help as a slow planner.
5. Soak tests (10 min per game) on Kaggle hardware; hosted run.
6. Freeze, tag, submit.
