# PixelPilot variant of the host's Drex Max starter. Two changes, nothing else:
#   1. the options are pruned per game to the controls the brief mentions (the model reads the whole list every time,
#      and its non-causal attention cannot reuse work between decisions, so a shorter list is faster and less noisy);
#   2. no padding: each reply goes out as soon as it is ready.
import io
import re
import time

from gga.protocol import Action
from PIL import Image

REPLY_SECONDS = 0.0

ARROWS = ['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']
ALL_KEYS = [['Space'], ['Enter'], ['ArrowLeft'], ['ArrowRight'], ['ArrowUp'], ['ArrowDown'], ['w'], ['a'], ['s'], ['d'],
            ['Shift'], ['Control'], ['Escape'], ['Tab'], ['Backspace'], *[[k] for k in 'bcefghijklmnopqrtuvxyz0123456789'],
            *[[v, h] for v in ['ArrowUp', 'ArrowDown'] for h in ['ArrowLeft', 'ArrowRight']],
            *[[v, h] for v in 'ws' for h in 'ad'], *[[k, 'Space'] for k in ['ArrowLeft', 'ArrowRight', 'a', 'd']]]
FINE, COARSE = (15, 13), (5, 5)


def cells(cols, rows):
    return [((c + 0.5) / cols, (r + 0.5) / rows) for r in range(rows) for c in range(cols)]


def keys_in_brief(info):
    """(key combos the brief names, whether it mentions the mouse). Errs on the side of keeping a key."""
    raw = str(info.get('controls') or '')
    text = raw.lower()
    found = []

    def add(*combo):
        if list(combo) not in found:
            found.append(list(combo))

    arrows = bool(re.search(r'\barrows?\b', text))
    wasd = bool(re.search(r'\bwasd\b', text)) or len(set(re.findall(r"(?<![A-Za-z'])([WASD])(?![A-Za-z'])", raw))) >= 2
    if arrows:
        for k in ARROWS:
            add(k)
        for v in ('ArrowUp', 'ArrowDown'):
            for h in ('ArrowLeft', 'ArrowRight'):
                add(v, h)
    if wasd:
        for k in 'wasd':
            add(k)
        for v in 'ws':
            for h in 'ad':
                add(v, h)
    singles = set()
    for m in re.finditer(r"\b(?:press|hold|tap|use|hit|with|key)\s+(?:the\s+)?['\"]?([A-Za-z0-9])['\"]?(?![A-Za-z0-9'])", raw, re.I):
        singles.add(m.group(1).lower())
    singles |= {c.lower() for c in re.findall(r"(?<![A-Za-z0-9'])([B-HJ-Z])(?![A-Za-z0-9'])", raw)}
    rng = re.search(r'\b([0-9])\s*(?:-|–|to)\s*([0-9])\b', text)
    if rng and int(rng.group(1)) < int(rng.group(2)):
        singles |= {str(i) for i in range(int(rng.group(1)), int(rng.group(2)) + 1)}
    for k in sorted(singles):
        add(k)
    for word, name in (('space', 'Space'), ('spacebar', 'Space'), ('enter', 'Enter'), ('return', 'Enter'), ('shift', 'Shift'),
                       ('ctrl', 'Control'), ('control key', 'Control'), ('escape', 'Escape'), ('esc', 'Escape'),
                       ('tab', 'Tab'), ('backspace', 'Backspace'), ('any key', 'Space')):
        if re.search(r'\b' + word + r'\b', text):
            add(name)
    if ['Space'] in found:
        for k in (['ArrowLeft'], ['ArrowRight'], ['a'], ['d']):
            if k in found:
                add(k[0], 'Space')
    pointer = bool(re.search(r'\b(click\w*|mouse|pointer|cursor|drag\w*|touch\w*|tap on|aim)\b', text))
    return found, pointer


def build_options(info):
    keys, pointer = keys_in_brief(info)
    if not keys and not pointer:                                  # the brief says nothing we understand: change nothing
        keys, grid = ALL_KEYS, FINE
    else:
        for basic in (['Space'], ['Enter']):                      # start and restart screens
            if basic not in keys:
                keys = keys + [basic]
        grid = FINE if pointer else COARSE                        # coarse clicks still reach menu buttons
    return {'wait': None,
            **{'hold ' + ' and '.join(k): k for k in keys},
            **{f'click {x:.0%} {y:.0%}': (x, y) for x, y in cells(*grid)}}


INSTRUCTIONS = ('You are playing the video game in the image. Choose the input that best makes progress in the game. '
                'hold X holds key X until your next choice, and choosing it again presses it again. '
                'click X% Y% clicks X% across and Y% down the screen. wait lets go of every key and button.')


class Agent:
    def __init__(self):
        self.brief = None
        self.options, self.question = {}, None
        self.last_action = 'none'
        self.probability = 0
        self.thought_s = 0

    def step(self, obs, tools):
        start = time.time()
        brief = (obs.info.get('description'), obs.info.get('controls'))
        if brief != self.brief:                                   # a new game
            self.brief, self.last_action = brief, 'none'
            self.options = build_options(obs.info)
            self.question = {'type': 'choice', 'criteria': dict.fromkeys(self.options), 'instructions': INSTRUCTIONS}
            print(f'options for this game: {len(self.options)}', flush=True)
        frame = Image.open(io.BytesIO(obs.image)).convert('RGB')
        frame.thumbnail((768, 768))
        state = (f"Brief: {obs.info['description']}\nControls: {obs.info['controls']}\n"
                 f"Previous action: {self.last_action}")
        probabilities = model.predict([{'state': state, 'question': self.question, 'images': [frame]}])[0]
        best = max(range(len(self.options)), key=probabilities.__getitem__)
        self.last_action, target = list(self.options.items())[best]
        self.probability = probabilities[best]
        self.thought_s = time.time() - start
        time.sleep(max(0, REPLY_SECONDS - self.thought_s))
        if target is None:
            return Action('wait', {'duration_ms': 1, 'release_inputs': True})
        if isinstance(target[0], str):
            return Action('sequence', {'steps': [{'keys': [], 'duration_ms': 50}, {'keys': target, 'duration_ms': 0}]})
        x, y = target
        return Action('click', {'x': round(x * (obs.info['width'] - 1)), 'y': round(y * (obs.info['height'] - 1))})
