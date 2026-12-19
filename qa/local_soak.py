"""Exercise the shipped Game and AgentSession directly, with sparse screenshots and a local wall budget."""
import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

from gga.agent_worker import AgentSession
from gga.game import Game
from gga.runner import _end_frame, _play
from gga.spec import load_games


class LocalClient:
    """The same observation, input and health interface used by the runner's turn loop."""
    def __init__(self, game, output):
        self.game = game
        self.output = output
        self.next_snapshot = 0

    def observe(self):
        obs = self.game.get_observation()
        if obs.elapsed_s >= self.next_snapshot:
            (self.output / f"frame_{obs.frame:06d}.jpg").write_bytes(obs.image)
            self.next_snapshot = 30 * (1 + int(obs.elapsed_s // 30))
        return obs

    def act(self, action, notice=None, seen=True):
        return self.game.handle_tool(action.tool, action.params, notice, seen)

    def health(self):
        reading = self.game.reading or {}
        return {"score": self.game.get_score(), "state": reading.get("state"), "value": reading.get("value")}


def write_json(path, payload):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def episode(session, game_id, minutes, wall_s, output):
    output.mkdir()
    worker = session.ready()
    game = Game(game_id)
    client = LocalClient(game, output)
    result = {"game": game_id, "minutes": minutes, "steps": 0}
    try:
        options = {"minutes": minutes}
        if wall_s is not None:
            options["wall_s"] = wall_s
        game.initialize(options)
        with (output / "steps.jsonl").open("w") as trace:
            obs, _ = _play(client, session, worker, game.tools(), trace, result, None,
                           _end_frame(game_id, minutes))
        if obs is not None:
            (output / "final.jpg").write_bytes(obs.image)
        result["elapsed_s"] = game.elapsed_s
        result.setdefault("status", "ok")
        if game.driver_error:
            result["status"] = "driver_error"
        elif result.get("action_errors") and result["status"] == "ok":
            result["status"] = "action_error"
    except BaseException as exc:
        result.update(status="interrupted" if isinstance(exc, KeyboardInterrupt) else "error",
                      failure=repr(exc))
        raise
    finally:
        game.stop()
        result.update(wall_capped_s=game.wall_capped, cadence_stats=game.cadence_stats,
                      render_stats=game.render_stats, score=game.get_score(),
                      worker_restarts=session.restarts)
        write_json(output / "episode.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agent", required=True, type=Path)
    parser.add_argument("--minutes", type=float, default=10)
    parser.add_argument("--wall-s", type=float)
    parser.add_argument("--games", nargs="+", default=["asteroid_capitalist", "blarglike", "cavebots", "off_line"])
    args = parser.parse_args()
    if not math.isfinite(args.minutes) or args.minutes <= 0:
        parser.error("minutes must be positive and finite")
    if args.wall_s is not None and (not math.isfinite(args.wall_s) or args.wall_s <= 0):
        parser.error("wall-s must be positive and finite")
    if len(set(args.games)) != len(args.games) or set(args.games) - set(load_games()):
        parser.error("Provide distinct game IDs from the attached dataset")
    agent = args.agent.resolve(strict=True)
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = {"mode": "local direct Game API; sparse frames; separate from standard runner gate",
                "agent": str(agent), "agent_file": hashlib.sha256(agent.read_bytes()).hexdigest(),
                "games": args.games, "minutes": args.minutes, "wall_s": args.wall_s,
                "seed": os.environ.get("GGA_SEED", "default")}
    write_json(output / "run.json", manifest)
    session = AgentSession(str(agent), log_path=str(output / "agent.log"))
    try:
        for name in args.games:
            print(f"Starting {name}", flush=True)
            result = episode(session, name, args.minutes, args.wall_s, output / name)
            print(f"{name}: {result['status']} at {result.get('elapsed_s')} game seconds", flush=True)
        manifest["worker_restarts"] = session.restarts
        write_json(output / "run.json", manifest)
    finally:
        session.close()
    reports = [json.loads((output / g / "episode.json").read_text()) for g in args.games]
    full = all(r["status"] == "ok" and r.get("wall_capped_s") is None and r["worker_restarts"] == 0
               and r["elapsed_s"] == round(args.minutes*1200)/20 for r in reports)
    if not full:
        sys.exit("One or more games ended early; inspect each episode summary")


if __name__ == "__main__":
    main()
