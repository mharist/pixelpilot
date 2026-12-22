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

## After step 3b: generic perception pilot (2026-12-19)

Same eight games, 3 seeds, 1 game-minute, OCR off. Only the fallback path changed.

| game | v2 | v3a | v3b | oracle | norm (v3b) |
|---|---|---|---|---|---|
| breakout | 0 | 3.0 | 21.0 | 11.0 | 1.00 |
| runner | 19 | 19 | 113.7 | 195 | 0.58 |
| snake | 0 | 0.3 | 0 | 13.3 | 0.00 |
| invaders | 103 | 180 | 260 | 100 | 1.00 |
| whack | 99 | 99 | 99 | 149 | 0.66 |
| maze | 0 | 0 | 2.7 | 5.3 | 0.50 |
| dodge | 0 | 1.0 | 12.7 | 17.0 | 0.75 |
| pong | 0 | 3.0 | 5.0 | 6.0 | 0.83 |
| **mean norm** | **0.22** | **0.33** | **0.67** | | |

What the pilot does: tracks coloured blobs, finds the avatar as the blob whose motion depends on the key,
learns each key's step from presses that really moved it (name prior for keys that were always blocked),
learns good/deadly kinds from contact, picks avoid vs intercept by survival time, plans a BFS path over
walkable colours when there is terrain, and times single-key jumps from the avatar's own air-time.

Known weak spots: snake (head moves by itself, so "no key = no move" is wrong); pointer games have no pilot;
cluttered/textured scenes (>160 blobs) fall back to the blind cycle; avoid-vs-intercept needs game overs to learn.
Caveat: tuned against these eight games, so these numbers flatter it. A held-out set is the next measurement.

Checks: 31/31 tests (9 new pilot tests), QA scripts pass, Off Line and Blarglike smoke unchanged
(Blarglike floor 2 / score 4 / battery 29, Off Line 89 replies, 0 refused). Mean decision time 4-55 ms here.

## Held-out set B and what it showed (2026-12-19)

Set B (crossing, catch, flap, arena, balloons) was written after v3b was frozen and committed before any agent
played it. Each version was scored ONCE (3 seeds, 1 game-minute, no OCR). Idle on catch is 3.7 (standing still catches a little).

| version | set A (dev) | set B (held out) |
|---|---|---|
| v1 frozen | 0.22 | 0.09 |
| v2 | 0.22 | 0.09 |
| v3a | 0.33 | 0.14 |
| v3b | 0.67 | 0.17 |

The honest transfer score of v3b was 0.17, not 0.67. Diagnosing B found general faults, fixed in v3c:
- "Press R after your last life to try again" was not parsed; with no restart key the same game over was reported
  every 2 s and polluted the "deadly" counts (209 false counts). Now parsed; one game over per episode; if no key is
  known the agent rotates Space, Enter, R and a centre click on a frozen screen.
- Policy choice (avoid vs intercept) judged by survival time never abandoned "avoid everything" in games where nothing
  kills you. Now judged by (things consumed - 4 x game overs) per minute, in 10 s test blocks at first.
- With no visible target the pilot stood still. It now prefers ground it has not visited.
- Big moving things (pipes) were thrown away as scenery. Only big things that stand still are scenery.

After the fixes (B is now development data, so these numbers are NOT held out): B 0.17 -> 0.29
(arena 2 -> 7.7, catch 4 -> 8.7), A 0.67 -> ~0.60-0.65 (1-minute runs charge the policy-testing cost to the score).
Still zero: crossing (no object to approach, goal is a region), flap (needs gap-height control, not jump timing),
snake (self-moving head). Balloons (pointer game, no pilot) 24.7 vs oracle 39.7.

Real-engine check: forcing the pilot onto real Off Line (30 game-s): runs cleanly (149 replies, 0 refused) but high score 5
vs 162 for the specialist, because it does not know the real objective (stay on the thin green line).
Conclusion: specialists stay; the pilot is a safety net for unknown games. A fresh set C is needed for the next honest score.

## Held-out set C and the v3d fixes (2026-12-19)

Set C (lanes, hop, munch, galaxy, moles) was written after v3c was frozen and committed before any agent played it.
Each version scored once (3 seeds, 1 game-minute, no OCR):

| version | set A (dev) | set B (held out once) | set C (held out once) |
|---|---|---|---|
| v1 frozen | 0.22 | 0.09 | 0.07 |
| v3a generic layer | 0.33 | 0.14 | 0.17 |
| v3b perception pilot | 0.67 | 0.17 | 0.12 |
| v3c pilot + B fixes | ~0.60 | (0.29, now dev) | 0.14 |

Honest reading: across the 10 held-out games the generic layer of v3a (read the brief, restart on a frozen screen)
transfers about as well as the whole perception pilot. The pilot's large gain on set A was mostly fitting set A.
Differences of a few hundredths are noise at 3 seeds and 1 minute. What generalises is the cheap part.

General faults found by diagnosing C, fixed in v3d (C and B are now development data, NOT held out):
- A blob that jumps further than the match radius (a lane change, a grid hop) started a fresh track each time, so the
  avatar was never found. Second-pass matching over longer distance for same-looking blobs.
- Jump pressed together with an arrow key credited the jump's motion to the arrow. Such presses are no longer attributed.
- Fire was tapped every other decision; a brief saying "hold Space to fire" now keeps it down (galaxy 37 -> 57).
- Pointer games assumed a dark neutral background and found no targets on green (moles 0 -> 17, all earlier versions 0).
  Click targets now come from the object detector; kinds of object clicked just before game overs are left alone.
- Objects leaving through the screen edge were counted as "eaten", which switched off avoidance (rival cars).

After v3d (development data): A 0.60, B 0.34, C 0.25. Still near zero: hop (gravity platformer), crossing (goal is a region),
flap (needs gap-height control), snake (self-moving head), munch (continuous motion in corridors; random does better).
Next honest score needs a fresh set D; I would rather spend effort on Kaggle measurements (docs/KAGGLE_CHECKLIST.md).
