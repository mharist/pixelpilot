# Changelog

## synth harness (2026-12-19)
- 8 synthetic games, protocol-faithful harness, idle/random/oracle references, `--no-ocr`.
- Baseline transfer score for v1 and v2: 0.22 (5 of 8 games at 0).

## v2 candidate (2026-12-19)
- Flower detour in grid skill (Blarglike): a flower within 5 steps outranks adjacent stairs.
- Stall recovery: restart after 3 failed directions + margin text + explicit restart key.
- Menu context: only click menu buttons on dark menu screens (Cavebots).
- Brief-grounded build key instead of a hard-coded Q.
- Evidence: Blarglike 30 game-s same board v1=6, v2=12 (n=1); Off Line 162 (n=1); 14/14 tests.

## v1 frozen (GPT phase)
- Four hand-coded skills (line, grid, aim, construct) plus a generic fallback.
