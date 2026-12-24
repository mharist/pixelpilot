"""python scripts/build_drex_pruned.py <host drex starter .ipynb> <output .ipynb>
Takes the host's Drex Max starter and swaps in drex/agent_cell.py and a timing Play cell. The model setup and
submit cells are left exactly as the host wrote them. The starter itself is not committed to this repo."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
starter, out = Path(sys.argv[1]), Path(sys.argv[2])
nb = json.loads(starter.read_text())
cells = nb["cells"]
assert "class Agent" in "".join(cells[3]["source"]) and "GGAInferenceServer" in "".join(cells[7]["source"]), "starter layout changed"

PLAY = '''# Timing check on the four sample games (skipped in the competition's run). No score is read locally.
import os
from statistics import median

if not os.getenv('KAGGLE_IS_COMPETITION_RERUN'):
    from gga.game import Game
    for name in ['off_line', 'blarglike', 'cavebots', 'asteroid_capitalist']:
        game = Game(name)
        game.initialize({'minutes': 20 / 60})
        tools, agent, thought, refused, used = game.tools(), Agent(), [], 0, {}
        while not game.is_terminal():
            obs = game.get_observation()
            action = agent.step(obs, tools)
            result = game.handle_tool(action.tool, action.params)
            thought.append(agent.thought_s)
            used[agent.last_action] = used.get(agent.last_action, 0) + 1
            if not result['ok'] and not game.is_terminal():
                refused += 1
        game.stop()
        top = sorted(used.items(), key=lambda kv: -kv[1])[:5]
        print(f'{name}: {len(agent.options)} options, {len(thought)} decisions, median {median(thought):.2f} s, '
              f'slowest {max(thought):.2f} s, refused {refused}, most chosen {top}', flush=True)
'''


def put(cell, text):
    cell["source"] = text.splitlines(keepends=True)
    if cell["cell_type"] == "code":
        cell["outputs"], cell["execution_count"] = [], None


put(cells[3], (root / "drex/agent_cell.py").read_text())
put(cells[4], "## 3. Play (timing check)\n\nPlays each sample game for 20 seconds and prints the number of options, the time per decision and the\nmost chosen actions. Skipped in the competition's run.\n")
put(cells[5], PLAY)
for c in cells:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
out.write_text(json.dumps(nb, indent=1))
print("wrote", out)
