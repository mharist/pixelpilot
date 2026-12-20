"""Tiny pure-Python game engine that speaks the competition's observation/action protocol.

Fidelity kept on purpose: 1600x1000 JPEG frames, 20 fps, a decision every 4 frames, held-key
programs (press_key, hold_keys, key_down/up, sequence, click, wait, skip), the 10 s watchdog,
refused replies, and a brief in obs.info. Games never see the agent; the agent never sees the game.
"""
from __future__ import annotations

import io
import random
from dataclasses import dataclass, field

from PIL import Image, ImageDraw, ImageFont

from gga.protocol import Action, Observation, normalize_key, validate

W, H, FPS, GRID, WATCHDOG = 1600, 1000, 20, 4, 200
FONT = ImageFont.load_default(size=34)
BIG = ImageFont.load_default(size=64)


@dataclass
class Input:
    """What a game sees for one frame."""
    keys: frozenset = frozenset()        # held, normalised ("a", "ArrowLeft", "Space"...)
    pressed: frozenset = frozenset()     # went down this frame
    pointer: tuple | None = None
    buttons: frozenset = frozenset()
    clicks: tuple = ()                   # ((x, y, button), ...) pressed this frame


class Game:
    """Subclass: set the class fields, implement reset/update/draw/oracle."""
    name = "game"
    genre = ""
    description = ""
    controls = ""
    bg = (16, 18, 28)
    ink = (255, 255, 255)

    def __init__(self, seed=0):
        self.rng = random.Random(seed)
        self.score = 0
        self.reset()

    def reset(self): ...
    def update(self, inp: Input): ...
    def draw(self, d: ImageDraw.ImageDraw): ...
    def oracle(self):
        """Privileged scripted player for reference scores: returns (keys, pointer, clicks)."""
        return set(), None, ()

    # helpers
    def text(self, d, xy, s, big=False, fill=None):
        d.text(xy, s, font=BIG if big else FONT, fill=fill or self.ink)

    def hud(self, d, extra=""):
        self.text(d, (30, 20), f"Score: {self.score}{extra}")


def render(game) -> bytes:
    img = Image.new("RGB", (W, H), getattr(game, "bg", (16, 18, 28)))
    game.draw(ImageDraw.Draw(img))
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=85)
    return out.getvalue()


def _norm(keys):
    return [normalize_key(k) for k in keys]


class Session:
    """Runs one game under the competition's timing rules and hands out Observations."""

    def __init__(self, game: Game, minutes=1.0, frames_in_obs=False):
        self.game, self.end_frame = game, int(minutes * 60 * FPS)
        self.frame = 0
        self.prev_keys = frozenset()
        self.program = []          # (start, end, keys, buttons, pointer, kind)
        self.pointer = None
        self.last = {}
        self.refused = 0
        self.info = {"description": game.description, "controls": game.controls, "width": W, "height": H,
                     "fps": FPS, "grid_frames": GRID, "watchdog_frames": WATCHDOG, "max_keys": 8, "max_steps": 200}

    @property
    def done(self):
        return self.frame >= self.end_frame

    def observe(self) -> Observation:
        info = dict(self.info, remaining_s=max(0.0, (self.end_frame - self.frame) / FPS))
        return Observation(render(self.game), self.frame / FPS, info, last_action=self.last, frame=self.frame)

    # ---- action -> program
    def _compile(self, tool, p):
        f = self.frame
        fr = lambda ms: max(1, round(ms * FPS / 1000))
        if tool == "press_key":
            return [(f, f + fr(p.get("hold_ms", 100)), _norm([p["key"]]), (), None, "once")]
        if tool == "hold_keys":
            return [(f, f + fr(p["duration_ms"]), _norm(p["keys"]), (), None, "once")]
        if tool == "key_down":
            return [(f, f + WATCHDOG, _norm([p["key"]]), (), None, "hold")]
        if tool == "key_up":
            held = {k for s, e, ks, *_ in self.program if s <= f < e for k in ks} - set(_norm([p["key"]]))
            return [(f, f + WATCHDOG, sorted(held), (), None, "hold")]
        if tool == "click":
            x, y, b = p["x"], p["y"], p.get("button", "left")
            return [(f, f + 2, (), (b,), (x, y), "click")]
        if tool == "move":
            return [(f, f + 1, (), (), (p["x"], p["y"]), "once")]
        if tool == "wait":
            return [(f, f + fr(p["duration_ms"]), (), (), None, "once")]
        if tool == "sequence":
            out, t = [], f
            for s in p["steps"]:
                n = s.get("duration_frames", None)
                n = round(s["duration_ms"] * FPS / 1000) if n is None else n
                pt = (s["x"], s["y"]) if "x" in s else None
                out.append((t, t + n, _norm(s.get("keys", [])), tuple(s.get("buttons", [])), pt, "seq"))
                t += n
            if out:                                   # last state stays held until the watchdog
                s, e, ks, bs, pt, _ = out[-1]
                out.append((e, e + WATCHDOG, ks, bs, pt, "seq"))
            return out
        return None

    def act(self, action: Action) -> Observation:
        report = {"tool": action.tool, "ok": True, "frame": self.frame, "dropped": []}
        if action.tool != "skip":
            try:
                params = validate(action.tool, action.params, W, H)
                prog = self._compile(action.tool, params)
                if prog is None:
                    raise ValueError("unsupported in synth")
                self.program = prog
            except ValueError as e:
                report.update(ok=False, error=str(e))
                self.refused += 1
        self.last = report
        for _ in range(GRID):
            if self.done:
                break
            self._tick()
        return self.observe()

    def _tick(self):
        f = self.frame
        keys, buttons, pointer = set(), set(), self.pointer
        for s, e, ks, bs, pt, kind in self.program:
            if s <= f < e:
                keys |= set(ks); buttons |= set(bs)
                if pt is not None:
                    pointer = pt
        click_down = frozenset(buttons) - getattr(self, "_prev_buttons", frozenset())
        clicks = tuple((pointer[0], pointer[1], b) for b in click_down) if pointer else ()
        self._prev_buttons = frozenset(buttons)
        self.pointer = pointer
        keys = frozenset(keys)
        self.game.update(Input(keys, keys - self.prev_keys, pointer, frozenset(buttons), clicks))
        self.prev_keys = keys
        self.frame += 1


# ------------------------------------------------------------------ policies
def run_agent(game, agent, minutes=1.0):
    from gga.protocol import tools
    s = Session(game, minutes)
    spec = tools(W, H)
    obs = s.observe()
    while not s.done:
        obs = s.act(agent.step(obs, spec))
    return game.score, s.refused


def run_idle(game, minutes=1.0):
    s = Session(game, minutes)
    while not s.done:
        s.act(Action("skip"))
    return game.score


def run_oracle(game, minutes=1.0):
    n = int(minutes * 60 * FPS)
    prev = frozenset()
    for _ in range(n):
        keys, pointer, clicks = game.oracle()
        keys = frozenset(keys)
        game.update(Input(keys, keys - prev, pointer, frozenset(["left"]) if clicks else frozenset(), tuple(clicks)))
        prev = keys
    return game.score


class RandomAgent:
    """Presses a random declared-looking key or clicks somewhere, every decision."""
    KEYS = ["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Space", "Enter", "a", "d", "w", "s"]

    def __init__(self, seed=0):
        self.r = random.Random(seed)

    def step(self, obs, tools):
        if self.r.random() < .3:
            return Action("click", {"x": self.r.randrange(W), "y": self.r.randrange(H)})
        return Action("press_key", {"key": self.r.choice(self.KEYS), "hold_ms": self.r.choice([50, 100, 300])})
