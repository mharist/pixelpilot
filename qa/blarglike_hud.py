"""Compare a shared game-time prefix of finished Blarglike recordings using the visible HUD."""
import argparse
import csv
import io
import json
import math
import re
import subprocess
from pathlib import Path

from PIL import Image

FIELDS = ("battery", "capacity", "nutrients", "floor", "score", "high_score")
HUD = re.compile(
    r"Battery\s*:\s*(\d+)\s*/\s*(\d+).*?Nutrients\s*:\s*(\d+).*?"
    r"Floor\s*:\s*(\d+).*?\bScore\s*:\s*(\d+).*?High\s+Score\s*:\s*(\d+)", re.I
)


def read_hud(image, dest):
    # Preserve the exact pixels for independent inspection, including OCR failures.
    image.save(dest)
    result = subprocess.run(["tesseract", str(dest), "stdout", "--psm", "7"],
                            capture_output=True, check=True, text=True)
    raw = " ".join(result.stdout.split())
    match = HUD.search(raw)
    return {"image": dest.name, "ocr": raw, **(dict(zip(FIELDS, match.groups())) if match else {})}


def load(root):
    episode = json.loads((root / "episode.json").read_text())
    if episode["game"] != "blarglike" or episode["status"] != "ok":
        raise ValueError(f"Cannot compare {root} with status {episode.get('status')}")
    steps = [json.loads(line) for line in (root / "steps.jsonl").read_text().splitlines()]
    timed = [r for r in steps if r.get("action_sent_wall_s") is not None]
    if not timed or episode.get("video_start_s") is None:
        raise ValueError(f"Missing synchronization data in {root}")
    (video,) = (root / "video").glob("*.webm")
    return episode, timed, video


def crop_at(video, when):
    """Return the native-width HUD strip at an elapsed video time."""
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-threads", "1",
                           "-ss", str(when), "-i", str(video), "-vf", "crop=iw:ceil(ih*0.036):0:0",
                                       "-frames:v", "1", "-threads", "1", "-c:v", "png",
                                       "-f", "image2pipe", "-"], capture_output=True, check=True).stdout


def sample(runs, output, interval):
    if interval <= 0:
        raise ValueError("Interval must be positive")
    loaded = {name: load(path) for name, path in runs.items()}
    horizon = math.floor(min(min(ep["elapsed_s"], steps[-1]["elapsed_s"])
                             for ep, steps, _ in loaded.values()))
    times = sorted(set(range(interval, horizon + 1, interval)) | {horizon})
    output.mkdir(parents=True, exist_ok=True)
    with (output / "hud.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["policy", "source", "target_game_s", "trace_game_s",
                                                   "video_s", *FIELDS, "image", "ocr"])
        writer.writeheader()
        for name, (ep, steps, video) in loaded.items():
            for t in times:
                row = min(steps, key=lambda r: abs(r["elapsed_s"] - t))
                when = row["action_sent_wall_s"] - ep["video_start_s"]
                data = crop_at(video, when)
                entry = {"policy": name, "source": "recording", "target_game_s": t,
                         "trace_game_s": row["elapsed_s"], "video_s": round(when, 3)}
                if data:
                    entry.update(read_hud(Image.open(io.BytesIO(data)), output / f"{name}_{t:04d}.png"))
                writer.writerow(entry)
            with Image.open(runs[name] / "final.jpg") as frame:
                hud = frame.crop((0, 0, frame.width, math.ceil(frame.height * .036)))
                writer.writerow({"policy": name, "source": "last_observation",
                                 "trace_game_s": "",
                                 **read_hud(hud, output / f"{name}_final.png")})
    return horizon


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--interval", type=int, default=20)
    parser.add_argument("episodes", type=Path, nargs="+", help="one POLICY/blarglike directory per policy")
    args = parser.parse_args()
    policies = {path.parent.name: path for path in args.episodes}
    if len(policies) != len(args.episodes):
        parser.error("Each policy directory must have a unique name")
    print("Shared observed horizon in game seconds", sample(policies, args.out, args.interval))
