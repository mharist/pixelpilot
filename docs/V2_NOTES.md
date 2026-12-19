# GGA v2 candidate (19 Dec 2026)

Frozen release (unchanged, still the reference): agent.py sha256 3c22b5919e19efc11324aee776900e49d7e261974238af0f282acb4325f4a36a

Candidate agent_v2.py sha256 f865a85998cbfd36a019e468192192fc5194b0a50ed678931f882f18f32c6e02
Built from experiments/flower_stall_v2.py plus menu_context.py and brief_bindings.py patches.

## What it adds over the release
1. Flower detour (Blarglike): stairs are no longer forced when adjacent; a flower within 5 steps wins.
2. Stall recovery (Blarglike): 3 different failed directions + margin text + explicit restart key in brief -> press restart.
3. Menu context (Cavebots/aim): a "button" is only clicked if the surrounding screen is dark (menu), not a tooltip.
4. Brief-grounded build key (Cavebots): reads K/B/Q from the brief, sends none if the brief names none.

## Verified here (1 CPU sandbox, local_soak, no video)
- 14/14 unit tests pass (test_grid generalised; notebook write cell rebuilt).
- binding_transfer, reset_memory (flat ~83.8 MB over 256 resets), switch_replay (32 refusals, 32 reloads), stalled_grid all behave as designed.
- Blarglike, same daily board, 30 game s: release 6 (floor 3, nutrients 2, battery 9/50); v2 12 (floor 3, nutrients 4, battery 31/50). ONE pair, ONE board.
- Off Line 30 game s: v2 162, 149 replies, 0 refused, all lag=1.

## Not verified yet
Cavebots and Asteroid Capitalist with v2; any run >60 game s; hosted Kaggle run; IPython notebook-cell check (IPython not installed in sandbox).
