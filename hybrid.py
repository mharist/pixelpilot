"""Hybrid agent: a fast reflex policy plus a slow model policy (Drex Max), chosen per game by what raises the
on-screen score. The model runs in a background thread so a 1 s inference never stalls the 200 ms game loop.

Safe by construction: no model -> reflex only; any exception -> skip; unreliable score -> the default arm.
"""
import io
import threading
import time

from gga.protocol import Action

try:                                   # in the Kaggle notebook the reflex agent is written as reflex_agent.py
    from reflex_agent import Agent as ReflexAgent
except ImportError:                    # in the repo it is agent.py
    from agent import Agent as ReflexAgent
from reward import RewardReader

# ---- the Drex Max action space, copied from the host's starter notebook (do not edit)
KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'], ['d'],
        ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'], *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],
        *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],
        *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]
GRID = 15, 13
CELLS = [((c + 0.5) / GRID[0], (r + 0.5) / GRID[1]) for r in range(GRID[1]) for c in range(GRID[0])]
OPTIONS = {'wait': None,
           **{'hold ' + ' and '.join(keys): keys for keys in KEYS},
           **{f'click {x:.0%} {y:.0%}': (x, y) for x, y in CELLS}}
QUESTION = {'type': 'choice', 'criteria': dict.fromkeys(OPTIONS), 'instructions': (
    'You are playing the video game in the image. Choose the input that best makes progress in the game. '
    'hold X holds key X until your next choice, and choosing it again presses it again. '
    'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')}

RELEASE = Action('wait', {'duration_ms': 1, 'release_inputs': True})


def to_action(target, width, height):
    if target is None:
        return RELEASE
    if isinstance(target[0], str):
        return Action('sequence', {'steps': [{'keys': [], 'duration_ms': 50}, {'keys': target, 'duration_ms': 0}]})
    x, y = target
    return Action('click', {'x': round(x * (width - 1)), 'y': round(y * (height - 1))})


class DrexPolicy:
    """Runs model.predict in a worker thread on the newest frame; poll() hands each decision out once."""

    def __init__(self, model):
        self.model, self.latest, self.pending = model, None, None
        self.last_action, self.lock, self.stop = 'none', threading.Lock(), False
        threading.Thread(target=self._loop, daemon=True).start()

    def reset(self):
        with self.lock:
            self.latest = self.pending = None
        self.last_action = 'none'

    def observe(self, obs):
        with self.lock:
            self.latest = (obs.image, dict(obs.info))

    def poll(self):
        with self.lock:
            action, self.pending = self.pending, None
        return action

    def _loop(self):
        from PIL import Image
        while not self.stop:
            with self.lock:
                item, self.latest = self.latest, None
            if item is None:
                time.sleep(.02)
                continue
            jpeg, info = item
            try:
                frame = Image.open(io.BytesIO(jpeg)).convert('RGB')
                frame.thumbnail((768, 768))
                state = f"Brief: {info['description']}\nControls: {info['controls']}\nPrevious action: {self.last_action}"
                p = self.model.predict([{'state': state, 'question': QUESTION, 'images': [frame]}])[0]
                best = max(range(len(OPTIONS)), key=p.__getitem__)
                self.last_action, target = list(OPTIONS.items())[best]
                action = to_action(target, info['width'], info['height'])
                with self.lock:
                    self.pending = action
            except Exception:
                time.sleep(.5)


class Agent:
    def __init__(self, drex=None, default_arm='reflex', block_s=25.0, sync_reward=False):
        if drex is None:
            try:
                import __main__
                model = getattr(__main__, 'model', None)
                drex = DrexPolicy(model) if model is not None else None
            except Exception:
                drex = None
        self.drex, self.default_arm, self.block_s = drex, default_arm, block_s
        self.reader = RewardReader(sync=sync_reward)
        self.last_t = None
        self.new_game()

    # ---- per-game state
    def new_game(self):
        self.reflex = ReflexAgent()
        self.reader.reset()
        if self.drex is not None:
            self.drex.reset()
        self.block, self.arm, self.block_t0, self.field = -1, None, 0.0, None
        self.rewards = {'reflex': [], 'drex': []}     # per block: (reward per active second or None, block index)
        self.history = []                              # (block, arm, rate or None)
        self.log = []
        self.prev_thumb, self.block_active = None, 0.0

    def activity(self, obs):
        """Seconds of this decision during which the screen was changing (a frozen screen is a menu or game over)."""
        try:
            import numpy as np
            from PIL import Image
            im = Image.open(io.BytesIO(obs.image)); im.draft('L', (160, 100))
            th = np.asarray(im.convert('L').resize((64, 40)), dtype=np.int16)
        except Exception:
            return .2
        moved = self.prev_thumb is not None and float(np.abs(th - self.prev_thumb)[4:].mean()) >= .3
        self.prev_thumb = th
        return .2 if moved else 0.0

    def arms(self):
        return ['reflex', 'drex'] if self.drex is not None else ['reflex']

    def pick(self, block):
        arms = self.arms()
        if len(arms) == 1:
            return 'reflex'
        if block < 4:
            return ['reflex', 'drex', 'reflex', 'drex'][block]
        # compare each block with its neighbour that used the other arm: the game drifts over time, so
        # adjacent blocks are the fairest pairs
        rate = {b: (a, r) for b, a, r in self.history if r is not None}
        diffs = [rate[b][1] - rate[b + 1][1] if rate[b][0] == 'drex' else rate[b + 1][1] - rate[b][1]
                 for b in rate if b + 1 in rate and rate[b][0] != rate[b + 1][0]]
        if self.field is None or len(diffs) < 2:
            return self.default_arm                       # no trustworthy score: do not guess
        d = sum(diffs) / len(diffs)
        scale = max([abs(r) for _, r in rate.values()] + [1e-9])
        if abs(d) < .1 * scale:
            best = self.default_arm
        else:
            best = 'drex' if d > 0 else 'reflex'
        if block % 5 == 0:                                # keep testing the other arm now and then
            return 'drex' if best == 'reflex' else 'reflex'
        return best

    def step(self, obs, tools):
        try:
            return self._step(obs, tools)
        except Exception:
            return Action('skip', {})

    def _step(self, obs, tools):
        t = obs.elapsed_s
        if self.last_t is not None and t < self.last_t - 5:
            self.new_game()
        self.last_t = t
        self.reader.submit(obs.image, t)
        self.block_active += self.activity(obs)
        block = int(t // self.block_s)
        switched = False
        if block != self.block:
            if self.arm is not None:
                self.field = self.reader.fields() or None
                r = self.reader.reward_between(self.block_t0, t, keys=self.field)
                rate = None if r is None or self.block_active < 6 else r / self.block_active
                self.rewards[self.arm].append((rate, self.block))
                self.history.append((self.block, self.arm, rate))
                self.block_active = 0.0
            new_arm = self.pick(block)
            self.log.append((round(t), new_arm, self.field is not None))
            switched = new_arm != self.arm
            self.arm, self.block, self.block_t0 = new_arm, block, t
            if switched:
                if new_arm == 'reflex':
                    self.reflex.reset_attempt()
                elif self.drex is not None:
                    self.drex.reset()
        if self.arm == 'drex' and self.drex is not None:
            self.drex.observe(obs)
            if switched:
                return RELEASE
            return self.drex.poll() or Action('skip', {})
        if switched:
            return RELEASE
        return self.reflex.step(obs, tools)
