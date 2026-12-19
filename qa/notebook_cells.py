"""Execute setup and IPython writefile in a temporary Kaggle-shaped directory tree."""
import argparse
import ast
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from IPython.core.interactiveshell import InteractiveShell

def main(dataset):
    project = Path(__file__).resolve().parents[1]
    cells = json.loads((project / "GGA_Offline_Agent.ipynb").read_text())["cells"]
    setup, write, serve = ["".join(cell["source"]) for cell in cells]
    assert ast.dump(ast.parse(serve)) == ast.dump(ast.parse(
        "from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n"
        "server = GGAInferenceServer()\nserver.run()"))
    shell = InteractiveShell.instance()
    checks = []
    for rel in ("generalist-gaming-agent", "competitions/generalist-gaming-agent",
                "datasets/owner/generalist-gaming-agent"):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            mount, output = root / "input", root / "working"
            attached = mount / rel
            attached.mkdir(parents=True)
            for child in ("gga", "kaggle_evaluation"):
                (attached / child).symlink_to(dataset / child, target_is_directory=True)
            output.mkdir()
            setup_cell = setup.replace('"/kaggle/input"', repr(str(mount)))
            write_cell = write.replace("%%writefile /kaggle/working/", f"%%writefile {output}/", 1)
            paths = sys.path[:]
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    shell.run_cell(setup_cell).raise_error()
                    shell.run_cell(write_cell).raise_error()
                assert Path(os.environ["GGA_ROOT"]) == attached
                source = (output / "agent.py").read_bytes()
                assert source == (project / "agent.py").read_bytes()
                checks.append({"attachment": rel, "setup": "pass", "writefile_sha256":
                               hashlib.sha256(source).hexdigest()})
            finally:
                sys.path[:] = paths
    print(json.dumps({"cases": checks, "server_cell": "unconditional call verified by syntax tree",
                      "hosted_transport_and_placeholder": "unverified"}, indent=2))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset", type=Path)
    main(p.parse_args().dataset.resolve(strict=True))
