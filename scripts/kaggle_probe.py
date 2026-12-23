"""Run this in a Kaggle notebook cell (with the competition dataset attached) and paste the output back.

    !python scripts/kaggle_probe.py --kit /kaggle/input/<dataset-folder>

It reports the facts that decide the architecture (CPU, RAM, GPU, which libraries and OCR exist)
and how long the agent takes per decision on this machine, with and without OCR. No game is launched.
"""
import argparse
import io
import os
import platform
import shutil
import statistics as st
import subprocess
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--kit", default="", help="folder that contains the gga package (found automatically if omitted)")
ap.add_argument("--decisions", type=int, default=150)
args = ap.parse_args()
repo = Path(__file__).resolve().parents[1]


def find_kit():
    """The folder that contains gga/protocol.py: the competition files, wherever Kaggle put them."""
    if args.kit:
        return Path(args.kit).resolve()
    for base in (Path("/kaggle/input"), Path.cwd(), repo.parent):
        for hit in sorted(base.glob("**/gga/protocol.py"))[:1] if base.exists() else []:
            return hit.parents[1]
    sys.exit("Could not find the competition files (a folder containing gga/protocol.py).\n"
             "In Kaggle, click 'Add Input' on the right and add the competition, then run this again.")


kit = find_kit()
print("repo        ", repo)
print("kit (gga)   ", kit)
sys.path[:0] = [str(kit), str(repo)]


def run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception as e:
        return f"unavailable ({e.__class__.__name__})"


print("== machine")
print("python      ", sys.version.split()[0], platform.platform())
print("cpu count   ", os.cpu_count(), "| affinity", len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else "?")
mem = Path("/proc/meminfo")
if mem.exists():
    print("ram         ", mem.read_text().splitlines()[0])
print("gpu         ", run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]) or "none")
print("tesseract   ", shutil.which("tesseract") or "NOT installed (agent runs without OCR)")
for mod in ("numpy", "scipy", "PIL", "playwright", "torch", "onnxruntime", "cv2"):
    try:
        m = __import__(mod)
        print(f"{mod:12s}", getattr(m, "__version__", "ok"))
    except Exception:
        print(f"{mod:12s}", "missing")

print("\n== agent latency (synthetic 1600x1000 frames, decisions of 1 game each)")
import agent
from gga.protocol import Action, Observation, tools
from PIL import Image, ImageDraw

spec = tools(1600, 1000)


def frame(i):
    im = Image.new("RGB", (1600, 1000), (16, 18, 28))
    d = ImageDraw.Draw(im)
    for k in range(12):
        d.rectangle([100 + k * 120 + (i * 7) % 40, 200 + (k % 4) * 150, 160 + k * 120 + (i * 7) % 40, 250 + (k % 4) * 150], fill=(200, 80 + k * 10, 60))
    d.ellipse([700 + (i * 9) % 200, 800, 760 + (i * 9) % 200, 860], fill=(90, 200, 255))
    out = io.BytesIO(); im.save(out, format="JPEG", quality=85)
    return out.getvalue()


briefs = {
    "keys+fire": {"description": "Shoot aliens.", "controls": "Press Enter to start. Arrow keys move; hold Space to fire."},
    "pointer": {"description": "Pop balloons.", "controls": "Click PLAY. Click balloons to pop them."},
}
for no_ocr in (False, True):
    if no_ocr:
        real = shutil.which
        shutil.which = lambda n, *a, **k: None if "tesseract" in str(n) else real(n, *a, **k)
    for name, info in briefs.items():
        a = agent.Agent()
        ms = []
        for i in range(args.decisions):
            obs = Observation(frame(i), i * .2, dict(info, width=1600, height=1000, fps=20, grid_frames=4), last_action={}, frame=i * 4)
            t = time.perf_counter(); a.step(obs, spec); ms.append((time.perf_counter() - t) * 1000)
        ms.sort()
        print(f"{'no OCR' if no_ocr else 'OCR   '} {name:10s} mean {st.mean(ms):5.0f} ms  p95 {ms[int(.95 * len(ms))]:5.0f} ms  max {ms[-1]:5.0f} ms  (budget per decision: 200 ms)")
print("\nPaste everything above back to Claude.")
