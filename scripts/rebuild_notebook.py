"""Rewrite the notebook's agent.py write-cell from agent.py (the parity test requires they match)."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root / "GGA_Offline_Agent.ipynb"
nb = json.loads(path.read_text())
header = "".join(nb["cells"][1]["source"]).split("\n", 1)[0]
nb["cells"][1]["source"] = (header + "\n" + (root / "agent.py").read_text()).splitlines(keepends=True)
path.write_text(json.dumps(nb, indent=1))
print("notebook rebuilt")
