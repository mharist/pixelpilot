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
