"""Reproduce the first visually reviewed reward in the frozen release's 7.2-second Asteroid recording."""
import argparse
import io
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

def collect(root, dest):
    ep = json.loads((root / "episode.json").read_text())
    rows = [json.loads(l) for l in (root / "steps.jsonl").read_text().splitlines()]
    video, = (root / "video").glob("*.webm")
    canvas = Image.new("RGB", (930, 348), "#18212c")
    draw = ImageDraw.Draw(canvas)
    selected = []
    dest.mkdir(parents=True, exist_ok=True)
    for index, frame in enumerate((108, 112, 116)):
        row, = [r for r in rows if r["frame"] == frame]
        when = row["action_sent_wall_s"] - ep["video_start_s"]
        data = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-threads", "1", "-ss", str(when),
                                        "-i", str(video), "-frames:v", "1", "-threads", "1",
                                        "-f", "image2pipe", "-c:v", "png", "-"])
        image = Image.open(io.BytesIO(data))
        x = 310 * index
        canvas.paste(image.crop((965, 225, 1430, 630)).resize((310, 270)), (x, 25))
        canvas.paste(image.crop((565, 1, 735, 38)), (x, 305))
        draw.text((x+8, 6), f'{row["elapsed_s"]:.1f} game seconds', fill="white")
        selected.append({"video_s": round(when, 3), **row})
    canvas.save(dest / "reward.png")
    (dest / "event.json").write_text(json.dumps(selected, indent=2) + "\n")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    collect(args.episode, args.dest)
