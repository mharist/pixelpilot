"""Audit each reported Blarglike restart against the HUD just before and after the input."""
import argparse
import csv
import io
from pathlib import Path

from PIL import Image
from blarglike_hud import FIELDS, crop_at, load, read_hud

def run(root, dest, restart_key):
    episode, steps, video = load(root)
    dest.mkdir(parents=True, exist_ok=True)
    with (dest / "restarts.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["event", "restart_frame", "trace_game_s",
                                "side", "policy_intent", "video_s", *FIELDS, "image", "ocr"])
        writer.writeheader()
        restarts = [s for s in steps if s.get("tool") == "press_key"
                    and s.get("params", {}).get("key") == restart_key and s.get("ok")]
        for index, event in enumerate(restarts, 1):
            frame = event["effect_frame"]
            for side, offset in (("before", -12), ("after", 32)):
                target = frame + offset
                entry = {"event": index, "restart_frame": frame, "side": side,
                         "policy_intent": event["meta"].get("intent")}
                if steps[0]["frame"] <= target <= steps[-1]["frame"]:
                    row = min(steps, key=lambda r: abs(r["frame"] - target))
                    when = row["action_sent_wall_s"] - episode["video_start_s"]
                    entry.update(trace_game_s=row["elapsed_s"], video_s=round(when, 3))
                    data = crop_at(video, when)
                    if data:
                        entry.update(read_hud(Image.open(io.BytesIO(data)), dest / f"event_{index:02}_{side}.png"))
                writer.writerow(entry)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--key", default="r")
    args = p.parse_args()
    run(args.episode, args.dest, args.key)
