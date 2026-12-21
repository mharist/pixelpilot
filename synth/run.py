"""python -m synth.run --agent agent.py --games snake,maze --minutes 1 --seeds 1,2

Prints idle / random / agent / oracle raw scores and the agent's normalised score
(agent - idle) / (oracle - idle), clipped to [0, 1]. Appends JSON lines to --log.
"""
import argparse
import importlib.util
import json
import statistics as st
import sys
import time

from .engine import RandomAgent, run_agent, run_idle, run_oracle
from .games_b import GAMES as GAMES_A
from .games_c import GAMES_B
from .games_d import GAMES_C


def load_agent(path):
    spec = importlib.util.spec_from_file_location("agent_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["agent_under_test"] = mod
    spec.loader.exec_module(mod)
    return mod.Agent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True)
    ap.add_argument("--set", default="a", choices=["a", "b", "c"], help="a, b = development games (b was held out once), c = held out")
    ap.add_argument("--games", default="all")
    ap.add_argument("--minutes", type=float, default=1.0)
    ap.add_argument("--seeds", default="1")
    ap.add_argument("--label", default="")
    ap.add_argument("--log", default="")
    ap.add_argument("--no-ocr", action="store_true", help="hide tesseract from the agent")
    ap.add_argument("--refs", action="store_true", help="also run idle, random and oracle")
    a = ap.parse_args()
    if a.no_ocr:
        import shutil
        real = shutil.which
        shutil.which = lambda name, *x, **k: None if "tesseract" in str(name) else real(name, *x, **k)
    Agent = load_agent(a.agent)
    GAMES = {"a": GAMES_A, "b": GAMES_B, "c": GAMES_C}[a.set]
    names = list(GAMES) if a.games == "all" else a.games.split(",")
    seeds = [int(s) for s in a.seeds.split(",")]
    print(f"{'game':10s} {'idle':>6s} {'random':>7s} {'agent':>7s} {'oracle':>7s} {'norm':>6s} {'refused':>8s} {'s':>5s}")
    norms = []
    for n in names:
        row = {"idle": [], "random": [], "agent": [], "oracle": [], "refused": []}
        t0 = time.time()
        for sd in seeds:
            if a.refs:
                row["idle"].append(run_idle(GAMES[n](sd), a.minutes))
                row["oracle"].append(run_oracle(GAMES[n](sd), a.minutes))
                row["random"].append(run_agent(GAMES[n](sd), RandomAgent(sd), a.minutes)[0])
            score, refused = run_agent(GAMES[n](sd), Agent(), a.minutes)
            row["agent"].append(score); row["refused"].append(refused)
        m = {k: (st.mean(v) if v else float("nan")) for k, v in row.items()}
        norm = max(0.0, min(1.0, (m["agent"] - m["idle"]) / (m["oracle"] - m["idle"]))) if a.refs else float("nan")
        norms.append(norm)
        print(f"{n:10s} {m['idle']:6.1f} {m['random']:7.1f} {m['agent']:7.1f} {m['oracle']:7.1f} {norm:6.2f} {m['refused']:8.0f} {time.time()-t0:5.0f}", flush=True)
        if a.log:
            with open(a.log, "a") as f:
                f.write(json.dumps({"label": a.label, "game": n, "minutes": a.minutes, "seeds": seeds, **row, "norm": norm}) + "\n")
    if a.refs:
        print(f"{'MEAN':10s} {'':>6s} {'':>7s} {'':>7s} {'':>7s} {st.mean(norms):6.2f}")


if __name__ == "__main__":
    main()
