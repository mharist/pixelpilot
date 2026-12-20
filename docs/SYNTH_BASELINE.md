# Synthetic transfer baseline (2026-12-19)

Eight small games in genres the four practice games do not cover, run through a harness that keeps
the real protocol (1600x1000 JPEG, 20 fps, decision every 4 frames, held-key programs, refusals).
`norm = (agent - idle) / (oracle - idle)`, clipped to [0, 1]. The oracle is a privileged scripted player,
so norm 1.0 means "as good as a simple script that can see the game state".

1 game-minute, seeds 1,2,3 (mean of 3). v1 and v2 are identical here (v2 only touches Blarglike/Cavebots).

| game | genre | idle | random | agent | oracle | norm |
|---|---|---|---|---|---|---|
| breakout | Arcade | 0 | 3.0 | 0 | 11.0 | 0.00 |
| runner | Platformer | 0 | 23.0 | 19.0 | 195 | 0.10 |
| snake | Arcade | 0 | 0.3 | 0 | 13.3 | 0.00 |
| invaders | Shooter | 0 | 93.3 | 103.3 | 100 | 1.00 |
| whack | Clicker | 0 | 0 | 99.0 | 149 | 0.66 |
| maze | Adventure | 0 | 0 | 0 | 5.3 | 0.00 |
| dodge | Survival | 0 | 1.3 | 0 | 17.0 | 0.00 |
| pong | Sports | 0 | 0.7 | 0 | 6.0 | 0.00 |
| **mean** | | | | | | **0.22** |

OCR on/off changes no score (only latency: up to 0.5 s per OCR frame, no decision limit hit; limit is 90 s).

## Why the zeros (read from the code, to be confirmed by ablation)
- breakout, pong: brief says "Press Space to launch/serve" but the opener parser only knows start|begin|play,
  so the agent never presses Space. A game that waits for one key press scores 0 forever.
- snake, dodge: after a game over the agent never restarts (restart key is parsed but only used via OCR words).
  Exploration cycles directions blindly, with no sense of a goal.
- maze, pong: "WASD"/"W and S" bindings, or absent directions, leave the fallback with nothing to press.
- runner: taps Space blindly; random does as well.

Caveats: games are my guess at hidden genres; one oracle per game; 3 seeds; 1 game-minute only.
Reproduce: `python -m synth.run --agent agent.py --minutes 1 --seeds 1,2,3 --refs`

## After step 3a: generic opener, restart-on-frozen-screen, wider control parsing (2026-12-19)

Same games, seeds, minutes and `--no-ocr`. Only the fallback ("explore") path changed; the four specialist
skills and their brief parsing are byte-for-byte the same behaviour (checked by test and by parse snapshot).

| game | before (v2) | after (v3a) | oracle | norm after |
|---|---|---|---|---|
| breakout | 0 | 3.0 | 11.0 | 0.27 |
| runner | 19 | 19 | 195 | 0.10 |
| snake | 0 | 0.3 | 13.3 | 0.02 |
| invaders | 103 | 180 | 100 | 1.00 |
| whack | 99 | 99 | 149 | 0.66 |
| maze | 0 | 0 | 5.3 | 0.00 |
| dodge | 0 | 1.0 | 17.0 | 0.06 |
| pong | 0 | 3.0 | 6.0 | 0.50 |
| **mean norm** | **0.22** | **0.33** | | |

What 3a fixed: games that wait for one key press (breakout, pong), restart after game over (invaders).
What it did not: anything needing a goal. Maze and snake are still blind walks; runner jumps on a timer,
not at obstacles. That needs avatar/goal perception (step 3b).
Real-game smoke (18 game-s): Off Line 93, Blarglike floor 2 / score 4, no refusals.
