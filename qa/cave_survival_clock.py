"""Locate first-battle evidence on the same runner game clock for the stored Cavebots pair."""
import argparse
import io
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

def frames(root, scan_path, times, dest):
    ep = json.loads((root / "episode.json").read_text())
    scan = json.loads(scan_path.read_text())
    video, = (root / "video").glob("*.webm")
    assert ep["game"] == "cavebots" and ep["status"] == "ok" and video.name == scan["video"]
    rows = [json.loads(l) for l in (root / "steps.jsonl").read_text().splitlines()]
    points = []
    if scan["matches"]:
        mark = scan["matches"][0]["first_video_s"] + ep["video_start_s"]
        latest = next(r["elapsed_s"] for r in rows if r["action_sent_wall_s"] >= mark)
        times += [latest - 1, latest + 1]
    else:
        times += [rows[-1]["elapsed_s"]]
    images = []
    for t in times:
        row = min(rows, key=lambda r: abs(r["elapsed_s"] - t))
        when = row["action_sent_wall_s"] - ep["video_start_s"]
        raw = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-threads", "1", "-ss", str(when),
                                       "-i", str(video), "-frames:v", "1", "-threads", "1",
                                       "-f", "image2pipe", "-c:v", "png", "-"])
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        name = f'{dest.name}_{row["frame"]}.jpg'
        im.save(dest / name, quality=86)
        im.thumbnail((340, 192))
        images.append(im)
        points.append({"trace_game_s": row["elapsed_s"], "video_s": round(when, 3), "image": name})
    return points, images

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("control", "control_scan", "active", "active_scan", "output"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    result = {}
    sheet = Image.new("RGB", (340 * 4, 218 * 2), "#15202c")
    draw = ImageDraw.Draw(sheet)
    for i, (label, path, scan) in enumerate([("start_only", a.control, a.control_scan),
                                             ("active", a.active, a.active_scan)]):
        dest = a.output / label
        dest.mkdir(parents=True, exist_ok=True)
        points, images = frames(path, scan, [1.0, 92.0], dest)
        result[label] = points
        for j, (point, im) in enumerate(zip(points, images)):
            x, y = j*340, i*218
            sheet.paste(im, (x, y+24))
            draw.text((x+8, y+5), f'{label} | {point["trace_game_s"]:.1f} game seconds', fill="white")
    sheet.save(a.output / "comparison.jpg", quality=90)
    (a.output / "markers.json").write_text(json.dumps(result, indent=2) + "\n")
