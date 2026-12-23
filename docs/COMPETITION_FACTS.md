# Competition facts (from the Overview, Rules, Data tab and the two starter notebooks; read 2026-12-22)

Sources: competition pages and the host's two starter notebooks. Update this file when the pages change.

## Scoring and what counts
- 32 games, 10 genres, 10 game-minutes each. Score per game in [0,1]: (value - floor) / (human - floor), clipped; floor = doing nothing.
- Public leaderboard = mean of 16 games INCLUDING the four sample games. Private leaderboard = mean of the OTHER 16 and it
  decides the final ranking. => The four sample games do not count toward the final rank. Only generalisation to hidden games matters.
- Final rank uses the better private score of up to 2 selected final submissions. 1 submission per day.
- Entry/merger deadline 2027-02-22, final submission 2027-03-01 (23:59 UTC).

## Environment
- Notebook only, internet off, <= 9 h run time, RTX Pro 6000 (96 GB) GPU available. External data and pre-trained models allowed.
- Startup (everything before the server listens, including loading a model) <= 15 min. One decision <= 90 s, else that game ends.
- Run-to-run variation 0.001-0.01 (sampling / reply timing). A deterministic, fixed-latency agent repeats exactly.
- Local runs report NO score (no score readers). Only a hosted submission scores (about 6 h to appear).
- Winners must open-source under MIT (pretrained models with incompatible licences are exempt). No private code sharing outside a team.
- Competition data must not be redistributed: keep the GitHub repo PRIVATE (it holds a few sample-game screenshots).

## What an agent can use (obs)
image (current frame JPEG), frames (the 4 frames since the last decision), history (up to 8 earlier), held (keys/buttons/pointer now),
program, last_action, info (description, controls, remaining_s, width, height). Our agent uses only image so far.

## The two host starters (both: Save & Run All, then Submit; agent runs in the notebook, last cell starts the server)
- Gemma 4 31B (4-bit) via transformers: reply is a JSON action, one per ~1.25 s, coordinates on a 0-999 grid.
- Drex Max (Nace.AI open decision model, Open RAIL-M): one forward pass scores 255 fixed actions (keys, key pairs, 195 click cells).
- Both ignore obs.frames/held and pace replies at 1.25 s only for repeatability. Both are baselines to improve, not strong agents.
