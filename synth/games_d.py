"""Held-out set C: written after v3c was frozen. Never tuned against; score once."""
from collections import deque

from .engine import Game, W, H
from .games_a import rect


class Lanes(Game):
    name, genre = "lanes", "Racing"
    bg = (40, 100, 50)
    description = "Weave through traffic on the motorway and grab the fuel cans. Score is the cans collected."
    controls = "Press Space to start and to restart. Left and right arrow keys switch lane."
    X0, LW = 300, 200

    def reset(self):
        self.cur, self.lives, self.state, self.t, self.inv = 0, 3, "ready", 0, 0
        self.lane = 2
        self.items = []
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        if self.state != "play":
            if "Space" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        if "ArrowLeft" in inp.pressed: self.lane = max(0, self.lane - 1)
        if "ArrowRight" in inp.pressed: self.lane = min(4, self.lane + 1)
        self.t += 1; self.inv = max(0, self.inv - 1)
        sp = 14 + self.cur * .3
        if self.t % 34 == 0:
            self.items.append([self.rng.randrange(5), 60.0, self.rng.random() < .3])
        for it in self.items: it[1] += sp
        keep = []
        for l, y, can in self.items:
            if l == self.lane and 760 < y + 70 and y < 940:
                if can: self.cur += 1; self.score = max(self.score, self.cur); continue
                if not self.inv:
                    self.lives -= 1; self.inv = 40
                    if self.lives <= 0: self.state = "over"
            if y < H: keep.append([l, y, can])
        self.items = keep

    def draw(self, d):
        rect(d, self.X0, 0, self.LW * 5, H, (62, 64, 72))
        for i in range(1, 5):
            for y in range(0, H, 100): rect(d, self.X0 + i * self.LW - 4, y, 8, 50, (220, 220, 220))
        for l, y, can in self.items:
            cx = self.X0 + l * self.LW + self.LW / 2
            if can: rect(d, cx - 25, y, 50, 70, (60, 200, 255))
            else: rect(d, cx - 50, y, 100, 160, (230, 70, 50))
        if not (self.inv and self.inv % 6 < 3):
            rect(d, self.X0 + self.lane * self.LW + self.LW / 2 - 50, 800, 100, 160, (250, 215, 60))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "ready": self.text(d, (120, 420), "Press Space", True)
        if self.state == "over": self.text(d, (60, 420), "Game over - Space", True)

    def oracle(self):
        if self.state != "play": return ({"Space"} if self.rng.random() < .5 else set()), None, ()
        danger = lambda l: any(i[0] == l and not i[2] and i[1] > 150 and i[1] < 960 for i in self.items)
        cans = [i for i in self.items if i[2] and i[1] < 900]
        want = self.lane
        if danger(self.lane):
            for l in sorted(range(5), key=lambda l: abs(l - self.lane)):
                if not danger(l): want = l; break
        elif cans:
            c = max(cans, key=lambda i: i[1])
            if not danger(c[0]): want = c[0]
        if self.t % 2: return set(), None, ()
        return ({"ArrowRight"} if want > self.lane else {"ArrowLeft"} if want < self.lane else set()), None, ()


class Hop(Game):
    name, genre = "hop", "Platformer"
    bg = (120, 90, 170)
    description = "Leap across the ledges collecting gold coins while the slime patrols below. Score is the coins grabbed."
    controls = "Left and right arrow keys run. Press Space to jump. Press Enter to try again after the third bump."
    PLAT = [(200, 760, 500), (600, 620, 500), (1000, 480, 500)]

    def reset(self):
        self.cur, self.lives, self.state, self.inv, self.tick = 0, 3, "play", 0, 0
        self.x, self.y, self.vy, self.ground = 120.0, 900.0, 0.0, True
        self.sx, self.sv = 900.0, 4.0
        self.coin = self._coin()
        self.score = getattr(self, "score", 0)

    def _coin(self):
        px, py, pw = self.rng.choice(self.PLAT + [(100, 900, 1400)])
        return [self.rng.randrange(int(px + 40), int(px + pw - 40)), py - 50]

    def _land(self, old_y):
        """Platform top the player lands on this frame (one-way ledges), else the ground."""
        if self.vy >= 0:
            for px, py, pw in self.PLAT:
                if px - 20 < self.x < px + pw + 20 and old_y <= py + 1 and self.y >= py: return py
        return 900.0 if self.y >= 900 else None

    def update(self, inp):
        self.tick = getattr(self, "tick", 0) + 1
        if self.state == "over":
            if "Enter" in inp.pressed:
                best = self.score; self.reset(); self.score = best
            return
        self.x += 9 * (("ArrowRight" in inp.keys) - ("ArrowLeft" in inp.keys))
        self.x = min(W - 40, max(40, self.x))
        if self.ground and "Space" in inp.pressed: self.vy = -27; self.ground = False
        old_y = self.y
        self.vy += 1.5; self.y += self.vy
        fl = self._land(old_y)
        if fl is not None: self.y, self.vy, self.ground = fl, 0.0, True
        else: self.ground = False
        if self.ground and self.y < 900 and not any(px - 20 < self.x < px + pw + 20 and abs(self.y - py) < 2 for px, py, pw in self.PLAT):
            self.ground = False              # walked off a ledge
        self.sx += self.sv
        if self.sx > 1500 or self.sx < 700: self.sv = -self.sv
        self.inv = max(0, self.inv - 1)
        if abs(self.x - self.coin[0]) < 55 and abs((self.y - 35) - self.coin[1]) < 60:
            self.cur += 1; self.score = max(self.score, self.cur); self.coin = self._coin()
        if not self.inv and abs(self.x - self.sx) < 55 and self.y > 860:
            self.lives -= 1; self.inv = 50
            if self.lives <= 0: self.state = "over"

    def draw(self, d):
        rect(d, 0, 900, W, 100, (80, 150, 90))
        for px, py, pw in self.PLAT: rect(d, px, py, pw, 30, (160, 110, 70))
        cx, cy = self.coin; d.ellipse([cx - 22, cy - 22, cx + 22, cy + 22], fill=(255, 210, 40))
        d.ellipse([self.sx - 40, 860, self.sx + 40, 900], fill=(120, 230, 120))
        if not (self.inv and self.inv % 6 < 3): rect(d, self.x - 25, self.y - 70, 50, 70, (255, 130, 180))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "over": self.text(d, (430, 300), "Bumped out - Enter", True)

    def oracle(self):
        if self.state == "over": return ({"Enter"} if self.rng.random() < .5 else set()), None, ()
        cx, cy = self.coin
        tp = 0
        for i, (px, py, pw) in enumerate(self.PLAT, 1):
            if abs(cy + 50 - py) < 3 and px <= cx <= px + pw: tp = i
        cp = None
        if self.ground:
            cp = 0 if self.y >= 899 else next((i for i, (px, py, pw) in enumerate(self.PLAT, 1) if abs(self.y - py) < 2), 0)
        keys = set()

        def toward(tx, tol=15):
            if tx > self.x + tol: keys.add("ArrowRight")
            elif tx < self.x - tol: keys.add("ArrowLeft")
        near_slime = abs(self.sx + self.sv * 8 - self.x) < 110 and self.y > 860
        if cp is None or cp == tp or tp < cp:
            toward(cx)
        else:
            px, py, pw = self.PLAT[cp]
            lo, hi = px + 60, px + pw - 60
            toward(min(hi, max(lo, self.x + 30)), 4)
            if lo <= self.x <= hi: keys.add("Space")
        if self.ground and near_slime: keys.add("Space")
        if self.tick % 2: keys.discard("Space")        # a jump needs a fresh press
        return keys, None, ()


class Munch(Game):
    name, genre = "munch", "Arcade"
    bg = (10, 10, 30)
    description = "Gobble every pellet in the maze while the ghosts roam. Score is the pellets eaten."
    controls = "Steer with the arrow keys. Press Enter to start, and again after the last life."
    T, OX, OY, NX, NY = 70, 65, 170, 21, 11

    def reset(self):
        self.cur, self.lives, self.state = 0, 3, "ready"
        g = [[1] * self.NX for _ in range(self.NY)]
        st = [(1, 1)]; g[1][1] = 0
        while st:
            x, y = st[-1]
            o = [(x + dx, y + dy, dx // 2, dy // 2) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                 if 0 < x + dx < self.NX - 1 and 0 < y + dy < self.NY - 1 and g[y + dy][x + dx]]
            if not o: st.pop(); continue
            nx, ny, hx, hy = self.rng.choice(o); g[y + hy][x + hx] = 0; g[ny][nx] = 0; st.append((nx, ny))
        for _ in range(26):
            x, y = self.rng.randrange(2, self.NX - 2), self.rng.randrange(2, self.NY - 2)
            if g[y][x] and ((not g[y][x - 1] and not g[y][x + 1]) or (not g[y - 1][x] and not g[y + 1][x])): g[y][x] = 0
        self.g = g
        self.dots = {(x, y) for y in range(self.NY) for x in range(self.NX) if not g[y][x]} - {(1, 1)}
        self.p, self.dir, self.want, self.prog = (1, 1), (0, 0), (0, 0), 0
        self.ghosts = [{"p": (19, 9), "d": (-1, 0), "prog": 0}, {"p": (19, 1), "d": (0, 1), "prog": 0}]
        self.inv = 0
        self.score = getattr(self, "score", 0)

    def _open(self, p, d): return not self.g[p[1] + d[1]][p[0] + d[0]]

    def update(self, inp):
        if self.state != "play":
            if "Enter" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        for k, v in (("ArrowLeft", (-1, 0)), ("ArrowRight", (1, 0)), ("ArrowUp", (0, -1)), ("ArrowDown", (0, 1))):
            if k in inp.keys: self.want = v
        self.inv = max(0, self.inv - 1)
        self.prog += 1
        if self.prog >= 6:
            self.prog = 0
            if self._open(self.p, self.want): self.dir = self.want
            if self.dir != (0, 0) and self._open(self.p, self.dir): self.p = (self.p[0] + self.dir[0], self.p[1] + self.dir[1])
            if self.p in self.dots:
                self.dots.discard(self.p); self.cur += 1; self.score = max(self.score, self.cur)
                if not self.dots: self.reset_dots()
            for gh in self.ghosts:
                opts = [d for d in ((1, 0), (-1, 0), (0, 1), (0, -1)) if self._open(gh["p"], d) and d != (-gh["d"][0], -gh["d"][1])] or [(-gh["d"][0], -gh["d"][1])]
                if self.rng.random() < .35:
                    opts.sort(key=lambda d: abs(gh["p"][0] + d[0] - self.p[0]) + abs(gh["p"][1] + d[1] - self.p[1]))
                    gh["d"] = opts[0]
                else: gh["d"] = self.rng.choice(opts)
                gh["p"] = (gh["p"][0] + gh["d"][0], gh["p"][1] + gh["d"][1])
        if not self.inv and any(gh["p"] == self.p for gh in self.ghosts):
            self.lives -= 1; self.inv = 40; self.p, self.dir, self.want = (1, 1), (0, 0), (0, 0)
            if self.lives <= 0: self.state = "over"

    def reset_dots(self):
        self.dots = {(x, y) for y in range(self.NY) for x in range(self.NX) if not self.g[y][x]} - {self.p}

    def draw(self, d):
        for y in range(self.NY):
            for x in range(self.NX):
                if self.g[y][x]: rect(d, self.OX + x * self.T, self.OY + y * self.T, self.T, self.T, (40, 40, 170))
        for x, y in self.dots:
            cx, cy = self.OX + x * self.T + 35, self.OY + y * self.T + 35; d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(250, 240, 200))
        f = self.prog / 6
        px = self.OX + (self.p[0] + self.dir[0] * f * (1 if self._open(self.p, self.dir) else 0)) * self.T + 35
        py = self.OY + (self.p[1] + self.dir[1] * f * (1 if self._open(self.p, self.dir) else 0)) * self.T + 35
        if not (self.inv and self.inv % 6 < 3): d.ellipse([px - 28, py - 28, px + 28, py + 28], fill=(255, 225, 40))
        for gh in self.ghosts:
            gx = self.OX + (gh["p"][0] - gh["d"][0] * (1 - f)) * self.T + 35; gy = self.OY + (gh["p"][1] - gh["d"][1] * (1 - f)) * self.T + 35
            rect(d, gx - 28, gy - 28, 56, 56, (255, 90, 120))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "ready": self.text(d, (520, 60), "Press Enter", True)
        if self.state == "over": self.text(d, (440, 60), "Game over - Enter", True)

    def oracle(self):
        if self.state != "play": return ({"Enter"} if self.rng.random() < .5 else set()), None, ()
        bad = {gh["p"] for gh in self.ghosts}
        bad |= {(g["p"][0] + dx, g["p"][1] + dy) for g in self.ghosts for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))}
        start = self.p; prev = {start: None}; q = deque([start]); goal = None
        while q:
            c = q.popleft()
            if c in self.dots and c != start: goal = c; break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + dx, c[1] + dy)
                if 0 <= n[0] < self.NX and 0 <= n[1] < self.NY and not self.g[n[1]][n[0]] and n not in prev and n not in bad:
                    prev[n] = c; q.append(n)
        if goal is None: return set(), None, ()
        c = goal
        while prev[c] != start: c = prev[c]
        key = {(1, 0): "ArrowRight", (-1, 0): "ArrowLeft", (0, 1): "ArrowDown", (0, -1): "ArrowUp"}[(c[0] - start[0], c[1] - start[1])]
        return {key}, None, ()


class Galaxy(Game):
    name, genre = "galaxy", "Action"
    bg = (6, 6, 20)
    description = "Hold the line against waves of alien raiders sweeping down the screen. Score is ten per raider shot down."
    controls = "Press Enter to launch, and again after your last ship is lost. Fly with the arrow keys and hold Space to fire."

    def reset(self):
        self.cur, self.lives, self.state, self.t, self.inv, self.cool = 0, 3, "ready", 0, 0, 0
        self.x, self.y = W / 2, 850.0
        self.en, self.bul = [], []
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        if self.state != "play":
            if "Enter" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        k = inp.keys
        self.x += 11 * (("ArrowRight" in k) - ("ArrowLeft" in k)); self.y += 11 * (("ArrowDown" in k) - ("ArrowUp" in k))
        self.x = min(W - 40, max(40, self.x)); self.y = min(H - 50, max(500, self.y))
        self.t += 1; self.inv = max(0, self.inv - 1); self.cool = max(0, self.cool - 1)
        if "Space" in k and self.cool == 0: self.bul.append([self.x, self.y - 40]); self.cool = 8
        if self.t % max(18, 45 - self.cur // 40) == 0: self.en.append([self.rng.randrange(60, W - 60), 90.0, self.rng.random() * 6.28, 4 + self.cur / 150])
        for e in self.en: e[1] += e[3]; e[0] += 3 * __import__("math").sin(e[2] + self.t / 14)
        self.bul = [[x, y - 26] for x, y in self.bul if y > -30]
        for b in list(self.bul):
            for e in self.en:
                if abs(b[0] - e[0]) < 38 and abs(b[1] - e[1]) < 38:
                    self.en.remove(e); self.bul.remove(b); self.cur += 10; self.score = max(self.score, self.cur); break
        self.en = [e for e in self.en if e[1] < H + 40]
        if not self.inv and any(abs(self.x - e[0]) < 48 and abs(self.y - e[1]) < 48 for e in self.en):
            self.lives -= 1; self.inv = 50
            if self.lives <= 0: self.state = "over"

    def draw(self, d):
        for e in self.en: d.polygon([(e[0], e[1] + 32), (e[0] - 34, e[1] - 28), (e[0] + 34, e[1] - 28)], fill=(190, 90, 230))
        for x, y in self.bul: rect(d, x - 4, y, 8, 26, (255, 255, 130))
        if not (self.inv and self.inv % 6 < 3): d.polygon([(self.x, self.y - 40), (self.x - 34, self.y + 30), (self.x + 34, self.y + 30)], fill=(80, 220, 255))
        self.hud(d, f"   Ships: {self.lives}   Best: {self.score}")
        if self.state == "ready": self.text(d, (520, 460), "Press Enter", True)
        if self.state == "over": self.text(d, (440, 460), "Lost - press Enter", True)

    def oracle(self):
        if self.state != "play": return ({"Enter"} if self.rng.random() < .5 else set()), None, ()
        keys = {"Space"}
        ahead = [e for e in self.en if e[1] < self.y]
        threats = [e for e in self.en if abs(e[0] - self.x) < 110 and self.y - 260 < e[1] < self.y + 40]
        if threats:
            keys.add("ArrowLeft" if self.x > W / 2 else "ArrowRight") if min(abs(e[0] - self.x) for e in threats) < 70 else None
        elif ahead:
            e = max(ahead, key=lambda e: e[1]); dx = e[0] - self.x
            if dx > 16: keys.add("ArrowRight")
            elif dx < -16: keys.add("ArrowLeft")
        return keys, None, ()


class Moles(Game):
    name, genre = "moles", "Clicker"
    bg = (90, 150, 80)
    description = "Moles pop out of a field of burrows. Whack them, but leave the blue decoys alone. Score is the moles whacked."
    controls = "Click START. Click a brown mole to whack it with the mouse. Three decoy hits end the run; click START to go again."
    BTN = (600, 440, 400, 120)
    HOLES = [(400 + c * 400, 300 + r * 260) for r in range(3) for c in range(3)]

    def reset(self):
        self.cur, self.lives, self.state, self.t = 0, 3, "menu", 0
        self.up = None
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        bx, by, bw, bh = self.BTN
        if self.state != "play":
            if any(bx <= x < bx + bw and by <= y < by + bh for x, y, b in inp.clicks):
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        self.t += 1
        if self.up is None and self.t % 22 == 0:
            self.up = [self.rng.randrange(9), max(16, 34 - self.cur // 4), self.rng.random() < .25]
        elif self.up is not None:
            self.up[1] -= 1
            if self.up[1] <= 0: self.up = None
        for x, y, b in inp.clicks:
            if self.up is not None:
                hx, hy = self.HOLES[self.up[0]]
                if (x - hx) ** 2 + (y - hy) ** 2 < 100 ** 2:
                    if self.up[2]:
                        self.lives -= 1
                        if self.lives <= 0: self.state = "over"
                    else: self.cur += 1; self.score = max(self.score, self.cur)
                    self.up = None

    def draw(self, d):
        for i, (hx, hy) in enumerate(self.HOLES):
            d.ellipse([hx - 110, hy - 70, hx + 110, hy + 70], fill=(50, 35, 25))
            if self.up is not None and self.up[0] == i:
                col = (90, 120, 255) if self.up[2] else (150, 100, 60)
                d.ellipse([hx - 70, hy - 90, hx + 70, hy + 40], fill=col)
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state != "play":
            bx, by, bw, bh = self.BTN
            rect(d, bx, by, bw, bh, (200, 70, 50)); self.text(d, (bx + 95, by + 38), "START")

    def oracle(self):
        if self.state != "play":
            bx, by, bw, bh = self.BTN; c = (bx + bw // 2, by + bh // 2)
            return set(), c, ((c[0], c[1], "left"),) if self.rng.random() < .5 else ()
        if self.up is not None and not self.up[2]:
            hx, hy = self.HOLES[self.up[0]]; return set(), (hx, hy - 20), ((hx, hy - 20, "left"),)
        return set(), None, ()


GAMES_C = {c.name: c for c in (Lanes, Hop, Munch, Galaxy, Moles)}
