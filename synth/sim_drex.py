"""Test-only stand-ins for the Drex model: same interface as hybrid.DrexPolicy, but in game time."""
import random

from gga.protocol import Action

LATENCY_S = 1.04


class SimDrex:
    """mode 'random': picks random keys/clicks (a bad model). mode 'oracle': holds what the privileged
    scripted player wants at decision time (a good model with Drex's latency and hold-until-next-choice semantics)."""

    def __init__(self, game, mode="random", seed=0):
        self.game, self.mode, self.r = game, mode, random.Random(seed)
        self.pending, self.ready_at, self.t = None, 0.0, 0.0

    def reset(self):
        self.pending, self.ready_at = None, self.t + LATENCY_S

    def observe(self, obs):
        self.t = obs.elapsed_s
        if self.pending is None and self.t >= self.ready_at:
            self.pending = self._decide()
            self.ready_at = self.t + LATENCY_S

    def poll(self):
        a, self.pending = self.pending, None
        return a

    def _decide(self):
        if self.mode == "random":
            if self.r.random() < .3:
                return Action("click", {"x": self.r.randrange(1600), "y": self.r.randrange(1000)})
            keys = self.r.choice([["Space"], ["Enter"], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"], ["a"], ["d"], ["w"], ["s"], []])
            return Action("sequence", {"steps": [{"keys": [], "duration_ms": 50}, {"keys": keys, "duration_ms": 0}]})
        keys, pointer, clicks = self.game.oracle()
        if clicks:
            x, y, _ = clicks[0]
            return Action("click", {"x": int(x), "y": int(y)})
        return Action("sequence", {"steps": [{"keys": [], "duration_ms": 50}, {"keys": sorted(keys), "duration_ms": 0}]})
