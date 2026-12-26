"""python scripts/build_gga_diagnostic.py <public gga-agent notebook> <output .ipynb> [--think N] [--submit]
Builds from the public Qwen notebook (Apache 2.0, see SCORES.md). Default: swap the Submit cell for
diagnostic/eval_cell.py. --think N changes only the coach's thinking budget; --submit keeps the Submit cell.
The public notebook itself is not committed here."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
args = sys.argv[1:]
nb = json.loads(Path(args[0]).read_text())
last = nb["cells"][-1]
assert "GGAInferenceServer().run()" in "".join(last["source"]), "layout changed: last cell is not the Submit cell"
if "--think" in args:
    budget, hits = int(args[args.index("--think") + 1]), 0
    for c in nb["cells"]:
        src = "".join(c["source"])
        if "\nCOACH_THINK = 2000" in src:
            c["source"] = src.replace("\nCOACH_THINK = 2000", f"\nCOACH_THINK = {budget}").splitlines(keepends=True)
            hits += 1
    assert hits == 1, "COACH_THINK setting not found exactly once"
if "--submit" not in args:
    last["source"] = (root / "diagnostic/eval_cell.py").read_text().splitlines(keepends=True)
    nb["cells"][-2]["source"] = ["## 6. Diagnostic run (this copy does not submit)"]
for c in nb["cells"]:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
Path(args[1]).write_text(json.dumps(nb, indent=1))
print("wrote", args[1])
