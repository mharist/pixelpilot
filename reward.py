"""Reads the on-screen score so the agent can tell whether a policy is working.

Tesseract runs on the HUD in a background thread (or inline when sync=True, for tests). Every number it
finds is filed under a field key (its label word and screen position). A field "behaves like a score" when
it appears steadily and mostly only goes up; the agent uses increases of the best such field as reward.
Nothing here knows any game.
"""
import io
import re
import shutil
import subprocess
import tempfile
import threading
import time
from collections import defaultdict, deque

from PIL import Image

NUM = re.compile(r"^[^\d]{0,2}(\d[\d,]*(?:\.\d+)?)[^\d]{0,2}$")


def read_numbers(image, tesseract="tesseract", psm=11):
    """[(label, value, x, y)] for every number-like word Tesseract finds in the PIL image."""
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        image.save(f.name)
        try:
            out = subprocess.run([tesseract, f.name, "stdout", "--psm", str(psm), "tsv"],
                                 capture_output=True, text=True, timeout=20).stdout
        except Exception:
            return []
    rows = []
    for line in out.splitlines()[1:]:
        p = line.split("\t")
        if len(p) < 12 or not p[11].strip():
            continue
        try:
            conf = float(p[10])
        except ValueError:
            continue
        rows.append((int(p[2]), int(p[3]), int(p[4]), int(p[6]), int(p[7]), int(p[8]), conf, p[11].strip()))
    found, last_label = [], {}
    for block, par, ln, x, y, w, conf, text in rows:
        key = (block, par, ln)
        m = NUM.match(text)
        if m and conf >= 40:
            try:
                value = float(m.group(1).replace(",", ""))
            except ValueError:
                continue
            found.append((last_label.get(key, ""), value, x, y))
        elif re.search(r"[A-Za-z]{3,}", text):
            last_label[key] = re.sub(r"[^a-z]", "", text.lower())
    return found


class RewardReader:
    """Feed it frames with submit(); ask it for reward with reward_between(t0, t1)."""

    def __init__(self, sync=False, min_gap=1.5, tesseract=None):
        self.tesseract = tesseract or shutil.which("tesseract")
        self.sync, self.min_gap = sync, min_gap
        self.series = defaultdict(list)       # field -> [(t, value)]
        self.reads = 0
        self.latest = None
        self.last_ocr_t = -1e9
        self.cycle = 0
        self.lock = threading.Lock()
        self.stop = False
        if self.tesseract and not sync:
            threading.Thread(target=self._loop, daemon=True).start()

    def reset(self):
        with self.lock:
            self.series.clear()
            self.reads = 0
            self.last_ocr_t = -1e9

    @property
    def enabled(self):
        return bool(self.tesseract)

    def submit(self, jpeg, t):
        if not self.enabled or t - self.last_ocr_t < self.min_gap and not (self.sync and t < self.last_ocr_t):
            return
        if self.sync:
            self._ocr(jpeg, t)
        else:
            self.latest = (jpeg, t)

    def _loop(self):
        while not self.stop:
            item, self.latest = self.latest, None
            if item is None:
                time.sleep(.1)
                continue
            self._ocr(*item)

    def _ocr(self, jpeg, t):
        self.last_ocr_t = t
        try:
            img = Image.open(io.BytesIO(jpeg)).convert("RGB")
        except Exception:
            return
        W, H = img.size
        # the HUD band is cheap and usually enough; every other pass reads the whole frame too
        views = [img.crop((0, 0, W, int(H * .14))).resize((W * 2 // 2 * 1, int(H * .14) * 2))]
        if self.cycle % 2 == 1:
            scale = min(1.0, 1100 / W)
            views.append(img.resize((int(W * scale), int(H * scale))))
        self.cycle += 1
        with self.lock:
            self.reads += 1
        for view in views:
            sx = W / view.width
            for label, value, x, y in read_numbers(view, self.tesseract):
                key = (label, round(x * sx / 60), round(y * (H / view.height) / 40), view.height > H * .2)
                with self.lock:
                    self.series[key].append((t, value))

    # ---- which numbers behave like a score
    def candidates(self):
        out = []
        with self.lock:
            items = {k: list(v) for k, v in self.series.items()}
            reads = max(1, self.reads)
        for key, s in items.items():
            if len(s) < 3 or len(s) < .5 * reads:
                continue
            deltas = [b[1] - a[1] for a, b in zip(s, s[1:])]
            ups = sum(d > 0 for d in deltas)
            downs = sum(d < 0 for d in deltas)
            if ups < 1 or downs > .35 * max(1, ups + downs):
                continue                          # never rises, or keeps falling: not a score
            gain = sum(d for d in deltas if d > 0)
            out.append((gain, len(s), key))
        return sorted(out, reverse=True)

    def best_field(self):
        c = self.candidates()
        return c[0][2] if c else None

    def fields(self, n=3):
        """The few number series that behave like a score. A 'best score' only moves on a record and a
        'score' resets each life, so progress is measured over all of them, not one."""
        return [k for _, _, k in self.candidates()[:n]]

    def reward_between(self, t0, t1, keys=None):
        """Sum of the increases of the score-like fields inside [t0, t1] (falls are resets, ignored)."""
        keys = self.fields() if keys is None else keys
        if not keys:
            return None
        total = 0.0
        with self.lock:
            for key in keys:
                s = [(t, v) for t, v in self.series.get(key, []) if t0 <= t <= t1]
                total += sum(max(0.0, b[1] - a[1]) for a, b in zip(s, s[1:]))
        return total
