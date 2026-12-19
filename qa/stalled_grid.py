"""Replay frozen terminal and live frames, with and without confirmed movement inputs."""
from pathlib import Path
import csv
import sys
from unittest.mock import patch

from gga.protocol import Observation, validate

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "experiments"))
import flower_stall_v2 as candidate


def replay(jpeg, controls, refused):
    policy = candidate.Agent()
    attempts = 0
    with patch.object(candidate, "text_targets", return_value=[]):
        for tick in range(25):
            feedback = {"ok": not refused} if tick else {}
            action = policy.step(Observation(jpeg, tick / 5, {"controls": controls},
                                             frame=tick * 4, last_action=feedback), [])
            validate(action.tool, action.params, 1600, 1000)
            if action.params.get("key") == "r":
                return tick / 5, attempts
            attempts += int(action.params.get("key", "").startswith("Arrow"))
    return None, attempts


if __name__ == "__main__":
    writer = csv.writer(sys.stdout)
    writer.writerow(["frame", "explicit_restart", "refuse_after_first", "restart_s", "arrow_commands"])
    for folder, terminal in [("grid_retry", True), ("grid_warm", True), ("grid_normal", False),
                             ("message_trial", False), ("stair_check", False), ("release_transition", False)]:
        path = root / "evidence/completed" / folder / "blarglike/final.jpg"
        for declared, refused in [(True, False), (False, False), (True, True)]:
            controls = "Use arrow keys in a dungeon." + (" Press R to restart." if declared else "")
            restart, attempts = replay(path.read_bytes(), controls, refused)
            writer.writerow([folder, declared, refused, restart, attempts])
            assert (restart is not None) == (terminal and declared and not refused)
