"""python -m synth.run_hybrid --games breakout,moles --minutes 3
Compares: reflex alone | model alone (random, oracle) | hybrid(reflex + random model) | hybrid(reflex + oracle model)."""
import argparse
import time

import agent as reflex_mod
import hybrid
from gga.protocol import Action, tools
from .engine import Session, W, H
from .games_b import GAMES as A
from .games_c import GAMES_B as B
from .games_d import GAMES_C as C
from .sim_drex import SimDrex

ALL = {**A, **B, **C}


class ModelOnly:
    def __init__(self, sim): self.sim = sim
    def step(self, obs, tools_):
        self.sim.observe(obs)
        return self.sim.poll() or Action("skip", {})


def play(game, agent, minutes):
    s = Session(game, minutes); sp = tools(W, H); obs = s.observe()
    while not s.done:
        obs = s.act(agent.step(obs, sp))
    return game.score


ap = argparse.ArgumentParser()
ap.add_argument("--games", required=True)
ap.add_argument("--minutes", type=float, default=3)
ap.add_argument("--seed", type=int, default=1)
a = ap.parse_args()
print(f"{'game':9s} {'reflex':>7s} {'rand':>6s} {'oracle':>7s} | {'hyb+rand':>9s} {'hyb+orac':>9s}   arms(hyb+orac)")
for name in a.games.split(","):
    cls, sd = ALL[name], a.seed
    t0 = time.time()
    r = play(cls(sd), reflex_mod.Agent(), a.minutes)
    g = cls(sd); mr = play(g, ModelOnly(SimDrex(g, "random", sd)), a.minutes)
    g = cls(sd); mo = play(g, ModelOnly(SimDrex(g, "oracle", sd)), a.minutes)
    g = cls(sd); hr = play(g, hybrid.Agent(drex=SimDrex(g, "random", sd), sync_reward=True), a.minutes)
    g = cls(sd); ag = hybrid.Agent(drex=SimDrex(g, "oracle", sd), sync_reward=True); ho = play(g, ag, a.minutes)
    arms = "".join(x[1][0] for x in ag.log)
    print(f"{name:9s} {r:7.1f} {mr:6.1f} {mo:7.1f} | {hr:9.1f} {ho:9.1f}   {arms}  ({time.time()-t0:.0f}s)", flush=True)
