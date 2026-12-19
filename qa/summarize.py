"""Summarize actual runner reports. Usage: python qa/summarize.py RUN_DIR ..."""
import csv
import json
import math
import sys
from pathlib import Path


def summarize(run_dir):
    header = json.loads((run_dir / "run.json").read_text())
    for game in header["games"]:
        path = run_dir / game
        episode_file = path / "episode.json"
        if not episode_file.exists():
            yield {"run":run_dir.name, "game":game, "status":"incomplete"}
            continue
        episode = json.loads(episode_file.read_text())
        trace = [json.loads(s) for s in (path / "steps.jsonl").read_text().splitlines() if s.strip()]
        durations = sorted(r["meta"]["decision_ms"] for r in trace
                           if isinstance(r.get("meta"),dict) and "decision_ms" in r["meta"])
        cadence = episode.get("cadence_stats") or {}
        yield {
            "run":run_dir.name, "game":game, "status":episode["status"],
            "source_hash":header.get("agent_file"), "requested_s":round(header["minutes"]*60,3) if header.get("minutes") is not None else None,
            "elapsed_s":episode["elapsed_s"], "wall_capped_s":episode.get("wall_capped_s"),
            "replies":cadence.get("replies"), "refused":cadence.get("refused"),
            "dropped":cadence.get("dropped"), "behind":cadence.get("behind"),
            "decision_p95_ms":durations[math.ceil(len(durations)*.95)-1] if durations else None,
            "official_score":episode.get("score")
        }


if __name__ == "__main__":
    rows = [r for arg in sys.argv[1:] for r in summarize(Path(arg))]
    if not rows:
        sys.exit("Supply one or more runner output directories.")
    writer = csv.DictWriter(sys.stdout,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
    writer.writeheader()
    writer.writerows(rows)
