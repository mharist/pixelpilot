# PixelPilot diagnostic (replaces the Submit cell, so this copy cannot be submitted by mistake).
# The GENERAL agent - the one every hidden game gets - plays the four sample games, with no scripted solvers and no
# game_id/title/genre. Screenshots and timing are saved so we can see what it actually does.
import json, time, io
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw
from gga.game import Game
from gga.protocol import Action

GAMES = ['off_line', 'blarglike', 'cavebots', 'asteroid_capitalist']
MINUTES = 3
SHOTS = 5
OUT = Path('/kaggle/working')

if chromium.wait():
    print('warning: Chromium install returned an error')
MANAGER.wait_until(SERVE_AT_S)
print(f'model={MANAGER.state} at {time.time() - NOTEBOOK_START_TIME:.0f}s', flush=True)

agent = StartStepAgent()
report, rows = {}, []
for name in GAMES:
    shots, thought, used, refused, errors, last = [], [], Counter(), 0, [], None
    coach_before = dict(COACH_STATS)
    try:
        game = Game(name)
        game.initialize({'minutes': MINUTES})
        tools = game.tools()
        agent.reset_game()
        next_shot = 0.0
        while not game.is_terminal():
            obs = game.get_observation()
            obs.info = {k: v for k, v in obs.info.items() if k not in ('game_id', 'title', 'genre')}
            last = obs.image
            if obs.elapsed_s >= next_shot and len(shots) < SHOTS - 1:
                shots.append((obs.elapsed_s, obs.image))
                next_shot += MINUTES * 60 / (SHOTS - 1)
            try:
                action = agent.step(obs, tools)
                thought.append(agent.thought_s)
            except Exception as e:
                errors.append(repr(e)[:200])
                action = Action('skip', {})
            used[action.tool] += 1
            result = game.handle_tool(action.tool, action.params)
            if not result['ok'] and not game.is_terminal():
                refused += 1
        game.stop()
    except Exception as e:
        errors.append('game failed: ' + repr(e)[:300])
    if last is not None:
        shots.append((MINUTES * 60, last))
    ordered = sorted(thought) or [0]
    report[name] = {
        'decisions': len(thought), 'median_reply_s': round(ordered[len(ordered) // 2], 2),
        'p90_reply_s': round(ordered[int(.9 * (len(ordered) - 1))], 2), 'slowest_s': round(ordered[-1], 2),
        'actions': dict(used.most_common()), 'refused': refused, 'errors': len(errors), 'first_errors': errors[:3],
        'coach': {k: COACH_STATS[k] - coach_before.get(k, 0) for k in COACH_STATS if isinstance(COACH_STATS[k], (int, float))},
    }
    print(name, json.dumps(report[name]), flush=True)
    rows.append((name, shots))
    # rewrite the sheet after every game, so a later failure loses nothing
    cell_w, cell_h = 420, 262
    sheet = Image.new('RGB', (cell_w * SHOTS, (cell_h + 18) * len(rows)), 'white')
    draw = ImageDraw.Draw(sheet)
    for r, (game_name, game_shots) in enumerate(rows):
        for c, (t, jpeg) in enumerate(game_shots[:SHOTS]):
            frame = Image.open(io.BytesIO(jpeg)).convert('RGB')
            frame.thumbnail((cell_w - 4, cell_h - 4))
            sheet.paste(frame, (c * cell_w, r * (cell_h + 18) + 18))
            draw.text((c * cell_w + 4, r * (cell_h + 18) + 3), f'{game_name}  t={t:.0f}s', fill='black')
    sheet.save(OUT / 'eval_sheet.png')
    (OUT / 'eval_report.json').write_text(json.dumps(report, indent=1))

try:
    from IPython.display import display
    display(Image.open(OUT / 'eval_sheet.png'))
except Exception as e:
    print('sheet saved to', OUT / 'eval_sheet.png', repr(e))
