# Diagnostic of the public Qwen base: general agent on the four sample games, 3 game-minutes each (one run)

| game | decisions | median reply | coach calls | fallbacks | coach s/call | seen on screenshots |
|---|---|---|---|---|---|---|
| off_line | 482 | 0.25 s | 7 | 5 | 24 | score 46-47, high score 65; on the title screen at t=90 and t=180 |
| blarglike | 376 | 0.33 s | 16 | 1 | 11 | floor 1 throughout, high score 2 (small, blurry score bar) |
| cavebots | 362 | 0.36 s | 18 | 0 | 8 | digs a small area; iron 12, stone 7 |
| asteroid_capitalist | 401 | 0.37 s | 12 | 0 | 10 | money 580 / 0 / 820 / 100 |

No errors, no refused actions, every game got past its menu. "Fallback" = the coach's thinking hit COACH_THINK (2000 tokens)
and a second, non-thinking call salvaged the answer.

First single change to test: COACH_THINK 2000 -> 1000. Other games averaged ~430-750 thinking tokens per call (estimated
from characters), so it should mainly affect long-thinking cases. Not yet shown to help any score.
