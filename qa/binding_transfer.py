"""A development set of control descriptions and a recorded-frame construction probe."""
import csv
import sys
from pathlib import Path

from gga.protocol import Observation, validate

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from agent import parse_brief as original
from experiments.brief_bindings import Agent, parse_brief

cases = [
    ("Start: Enter. Jump: X.", "opener", "Enter"),
    ("Rotate with Z.", "tap", "z"),
    ("To retry, press R.", "restart", "r"),
    ("Use arrows. Restart with the Space bar.", "restart", "Space"),
    ("Start - Y.", "opener", "y"),
    ("Build with a factory.", "build_key", ""),
    ("Start with a fresh board.", "opener", ""),
    ("Jump: twice.", "tap", ""),
    ("Use arrows to rotate.", "tap", ""),
    ("Click Play to start. Press K to build.", "build_key", "k"),
    ("Hover and press Q, W, E or R to build.", "build_key", "q"),
    ("Build with B.", "build_key", "b"),
    ("Hover to see building prices.", "build_key", ""),
]

if __name__ == "__main__":
    writer = csv.writer(sys.stdout)
    writer.writerow(["controls", "field", "expected", "release", "candidate"])
    for controls, field, expected in cases:
        info = {"controls": controls, "description": "Earn coins."}
        prior = getattr(original(info), field, "")
        fixed = getattr(parse_brief(info), field)
        writer.writerow([controls, field, expected, prior, fixed])
        assert fixed == expected, (controls, field, expected, fixed)
    jpeg = (root / "evidence/completed/combined_four/cavebots/final.jpg").read_bytes()
    for controls, expected in [("Press K to build.", "k"), ("Build with B.", "b"),
                               ("Click to dig and build.", None)]:
        agent = Agent()
        agent.config = parse_brief({"description": "Build a factory.", "controls": controls})
        agent.reset_attempt()
        agent.last = .1
        agent.opened = True
        agent.attempt_steps = 3
        agent.open_frame = 19
        reply = agent.step(Observation(jpeg, 1.0, {"controls": controls}, frame=20,
                                       last_action={"ok": True}), [])
        validate(reply.tool, reply.params, 1600, 1000)
        keys = [k for step in reply.params.get("steps", []) for k in step.get("keys", [])]
        assert keys == ([expected] if expected else []), (controls, reply)
        writer.writerow([controls, "issued_build_key", expected, "", ",".join(keys)])
