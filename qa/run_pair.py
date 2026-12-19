"""Run the start-only baseline and candidate sequentially with the supplied harness."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

project = Path(__file__).resolve().parents[1]


def full_episode(path, game, minutes):
    if not path.is_file():
        return False
    try:
        episode = json.loads(path.read_text())
        render = episode.get("render_stats") or {}
        target_s = round(minutes * 60 * 20) / 20
        return (episode.get("game") == game and episode.get("status") == "ok"
                and episode.get("minutes") == minutes and episode.get("elapsed_s") == target_s
                and episode.get("wall_capped_s") is None and render.get("wall_capped_s") is None)
    except (ValueError, AttributeError):
        return False


def run(args, label, agent):
    output = args.out.resolve() / label
    # Refuse to mix evidence from different durations, policies, games or seeds.
    policy_hash = hashlib.sha256(agent.read_bytes()).hexdigest()
    request = {"policy_hash":policy_hash, "game":args.game, "minutes":args.minutes,
               "salt": args.salt}
    marker = output / "pair_request.json"
    episode = output / args.game / "episode.json"
    if marker.exists() and json.loads(marker.read_text()) != request:
        raise SystemExit(f"{output} belongs to another experiment. Choose a fresh output directory.")
    if episode.exists() and marker.exists():
        if full_episode(episode, args.game, args.minutes):
            print(f"Previously completed {label}",flush=True)
            return True
    if output.exists() and any(output.iterdir()):
        raise SystemExit(f"Partial or wall-capped evidence is preserved at {output}. Retry in a fresh directory.")
    output.mkdir(parents=True,exist_ok=True)
    with marker.open("x") as stream:
        json.dump(request, stream, indent=2)
    cmd = [sys.executable,"-m","gga.runner","--game",args.game,"--agent",str(agent),
           "--minutes",str(args.minutes),"--out",str(output)]
    if args.salt:
        cmd.extend(["--salt",args.salt])
    env = os.environ.copy()
    env["GGA_HEADLESS"] = "1"
    subprocess.run(cmd,cwd=args.dataset.resolve(),env=env,check=True)
    return full_episode(episode, args.game, args.minutes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--game",required=True)
    parser.add_argument("--minutes",type=float,default=10)
    parser.add_argument("--salt",default=os.environ.get("GGA_SEED_SALT") or None)
    parser.add_argument("--control", type=Path, default=project/"baselines/open_and_idle.py")
    parser.add_argument("--candidate", type=Path, default=project/"agent.py")
    args = parser.parse_args()
    if not math.isfinite(args.minutes) or args.minutes <= 0:
        parser.error("--minutes must be positive")
    idle = run(args, "start_only", args.control.resolve())
    active = run(args, "candidate", args.candidate.resolve())
    if not (idle and active):
        sys.exit("Pair incomplete. Inspect the saved episode summaries for actual game time and wall caps.")
