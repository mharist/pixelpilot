"""python scripts/build_gga_diagnostic.py <public gga-agent notebook> <output .ipynb>
Swaps the Submit cell of the public Qwen notebook (Apache 2.0, see SCORES.md) for diagnostic/eval_cell.py.
The notebook itself is not committed here."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
nb = json.loads(Path(sys.argv[1]).read_text())
last = nb["cells"][-1]
assert "GGAInferenceServer().run()" in "".join(last["source"]), "layout changed: last cell is not the Submit cell"
last["source"] = (root / "diagnostic/eval_cell.py").read_text().splitlines(keepends=True)
nb["cells"][-2]["source"] = ["## 6. Diagnostic run (this copy does not submit)"]
for c in nb["cells"]:
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
Path(sys.argv[2]).write_text(json.dumps(nb, indent=1))
print("wrote", sys.argv[2])
