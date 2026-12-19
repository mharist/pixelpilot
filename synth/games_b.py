"""Synthetic games, part 2: clicker, maze, dodge, pong."""
from collections import deque

from .engine import Game, W, H
from .games_a import rect


class Whack(Game):
    name, genre = "whack", "Clicker"
    description = "Glowing circles pop up and vanish quickly. Click as many as you can; three escapes end the run. Score is the circles hit."
    controls = "Click Start to begin. Click a circle to pop it with the mouse. Click Play Again after the run ends."
    BTN = (600, 440, 400, 120)

    def reset(self):
        self.cur, self.state, self.misses = 0, "menu", 0
        self.target, self.life, self.gap = None, 0, 10
        self.score = getattr(self, "score", 0)

    def _in_btn(self, x, y):
        bx, by, bw, bh = self.BTN
        return bx <= x < bx + bw and by <= y < by + bh

    def update(self, inp):
        if self.state in ("menu", "over"):
            if any(self._in_btn(x, y) for x, y, b in inp.clicks):
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        for x, y, b in inp.clicks:
            if self.target and (x - self.target[0]) ** 2 + (y - self.target[1]) ** 2 <= 60 ** 2:
                self.cur += 1; self.score = max(self.score, self.cur); self.target = None; self.gap = 8
        if self.target:
            self.life -= 1
            if self.life <= 0:
                self.misses += 1; self.target = None; self.gap = 8
                if self.misses >= 3: self.state = "over"
        else:
            self.gap -= 1
            if self.gap <= 0:
                self.target = (self.rng.randrange(120, W - 120), self.rng.randrange(160, H - 100))
                self.life = max(14, 34 - self.cur // 3)

    def draw(self, d):
        if self.target:
            x, y = self.target
            d.ellipse([x - 70, y - 70, x + 70, y + 70], fill=(120, 80, 20))
            d.ellipse([x - 55, y - 55, x + 55, y + 55], fill=(255, 220, 60))
        self.hud(d, f"   Misses: {self.misses}/3   Best: {self.score}")
        if self.state in ("menu", "over"):
            bx, by, bw, bh = self.BTN
            rect(d, bx, by, bw, bh, (40, 90, 200))
            self.text(d, (bx + 95, by + 38), "START" if self.state == "menu" else "PLAY AGAIN")

    def oracle(self):
        if self.state in ("menu", "over"):
            bx, by, bw, bh = self.BTN
            return set(), (bx + bw // 2, by + bh // 2), ((bx + bw // 2, by + bh // 2, "left"),) if self.rng.random() < .5 else ()
        if self.target: return set(), self.target, ((self.target[0], self.target[1], "left"),)
        return set(), None, ()


class Maze(Game):
    name, genre = "maze", "Adventure"
    description = "Find your way through the twisting maze to the green exit tile. Score is the number of mazes you have cleared."
    controls = "Move one tile per key press with WASD. Walls block you."
    T, OX, OY, NX, NY = 70, 65, 170, 21, 11

    def reset(self):
        self.cur = 0
        self.score = getattr(self, "score", 0)
        self._new()

    def _new(self):
        g = [[1] * self.NX for _ in range(self.NY)]
        stack = [(1, 1)]; g[1][1] = 0
        while stack:
            x, y = stack[-1]
            opts = [(x + dx, y + dy, dx // 2, dy // 2) for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2))
                    if 0 < x + dx < self.NX - 1 and 0 < y + dy < self.NY - 1 and g[y + dy][x + dx]]
            if not opts: stack.pop(); continue
            nx, ny, hx, hy = self.rng.choice(opts)
            g[y + hy][x + hx] = 0; g[ny][nx] = 0; stack.append((nx, ny))
        self.g, self.p, self.exit, self.lock = g, (1, 1), (self.NX - 2, self.NY - 2), 0

    def update(self, inp):
        self.lock = max(0, self.lock - 1)
        if self.lock: return
        for k, (dx, dy) in (("a", (-1, 0)), ("d", (1, 0)), ("w", (0, -1)), ("s", (0, 1))):
            if k in inp.pressed:
                nx, ny = self.p[0] + dx, self.p[1] + dy
                if not self.g[ny][nx]: self.p = (nx, ny); self.lock = 2
                break
        if self.p == self.exit:
            self.cur += 1; self.score = max(self.score, self.cur); self._new()

    def draw(self, d):
        for y in range(self.NY):
            for x in range(self.NX):
                rect(d, self.OX + x * self.T, self.OY + y * self.T, self.T, self.T, (50, 60, 90) if self.g[y][x] else (22, 26, 40))
        ex, ey = self.exit
        rect(d, self.OX + ex * self.T + 6, self.OY + ey * self.T + 6, self.T - 12, self.T - 12, (70, 220, 100))
        px, py = self.p
        rect(d, self.OX + px * self.T + 10, self.OY + py * self.T + 10, self.T - 20, self.T - 20, (255, 215, 60))
        self.hud(d, f"   Best: {self.score}")

    def oracle(self):
        prev, q = {self.p: None}, deque([self.p])
        while q:
            c = q.popleft()
            if c == self.exit: break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + dx, c[1] + dy)
                if not self.g[n[1]][n[0]] and n not in prev: prev[n] = c; q.append(n)
        c = self.exit
        while prev[c] != self.p and prev[c] is not None: c = prev[c]
        key = {(1, 0): "d", (-1, 0): "a", (0, 1): "s", (0, -1): "w"}[(c[0] - self.p[0], c[1] - self.p[1])]
        return ({key} if self.lock == 0 and self.rng.random() < .6 else set()), None, ()


class Dodge(Game):
    name, genre = "dodge", "Survival"
    description = "Rocks rain from the sky. Grab the gold coins and stay alive. Score is the number of coins collected."
    controls = "Move freely with the arrow keys or WASD. Press R to restart after your last heart is gone."

    def reset(self):
        self.cur, self.hearts, self.state, self.inv, self.t = 0, 3, "play", 0, 0
        self.x, self.y = W / 2, 800
        self.rocks, self.coins = [], []
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        if self.state == "over":
            if "r" in inp.pressed:
                best = self.score; self.reset(); self.score = best
            return
        k = inp.keys
        self.x += 14 * (("ArrowRight" in k or "d" in k) - ("ArrowLeft" in k or "a" in k))
        self.y += 14 * (("ArrowDown" in k or "s" in k) - ("ArrowUp" in k or "w" in k))
        self.x = min(W - 30, max(30, self.x)); self.y = min(H - 30, max(120, self.y))
        self.t += 1
        if self.t % 11 == 0: self.rocks.append([self.rng.randrange(40, W - 100), 0, self.rng.randrange(7, 14)])
        if self.t % 36 == 0: self.coins.append([self.rng.randrange(60, W - 60), 100, 6])
        for r in self.rocks: r[1] += r[2]
        for c in self.coins: c[1] += c[2]
        self.rocks = [r for r in self.rocks if r[1] < H]
        self.inv = max(0, self.inv - 1)
        for c in list(self.coins):
            if (c[0] - self.x) ** 2 + (c[1] - self.y) ** 2 < 55 ** 2:
                self.coins.remove(c); self.cur += 1; self.score = max(self.score, self.cur)
        self.coins = [c for c in self.coins if c[1] < H]
        if not self.inv and any(r[0] - 30 < self.x < r[0] + 90 and r[1] - 30 < self.y < r[1] + 90 for r in self.rocks):
            self.hearts -= 1; self.inv = 30
            if self.hearts <= 0: self.state = "over"

    def draw(self, d):
        for x, y, v in self.rocks: rect(d, x, y, 60, 60, (210, 70, 60))
        for x, y, v in self.coins: d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=(255, 215, 40))
        if not (self.inv and self.inv % 6 < 3):
            d.ellipse([self.x - 28, self.y - 28, self.x + 28, self.y + 28], fill=(90, 200, 255))
        self.hud(d, f"   Hearts: {self.hearts}   Best: {self.score}")
        if self.state == "over": self.text(d, (440, 500), "Game over - press R", True)

    def oracle(self):
        if self.state == "over": return ({"r"} if self.rng.random() < .5 else set()), None, ()
        best, pick = 1e18, set()
        for mv in (set(), {"ArrowLeft"}, {"ArrowRight"}, {"ArrowUp"}, {"ArrowDown"}, {"ArrowLeft", "ArrowUp"},
                   {"ArrowRight", "ArrowUp"}, {"ArrowLeft", "ArrowDown"}, {"ArrowRight", "ArrowDown"}):
            dx = 14 * (("ArrowRight" in mv) - ("ArrowLeft" in mv)); dy = 14 * (("ArrowDown" in mv) - ("ArrowUp" in mv))
            cost = 0
            for s in (3, 6, 9, 12):
                px, py = self.x + dx * s, self.y + dy * s
                for rx, ry, v in self.rocks:
                    if rx - 60 < px < rx + 120 and ry + v * s - 60 < py < ry + v * s + 120: cost += 1e5
            if self.coins:
                c = min(self.coins, key=lambda c: (c[0] - self.x) ** 2 + (c[1] - self.y) ** 2)
                cost += ((c[0] - (self.x + dx * 8)) ** 2 + (c[1] - (self.y + dy * 8)) ** 2) ** .5
            if cost < best: best, pick = cost, mv
        return pick, None, ()


class Pong(Game):
    name, genre = "pong", "Sports"
    description = "Rally the ball against the wall with your paddle. Score is the number of returns before you run out of lives."
    controls = "Press Space to serve, and again to restart. Move your paddle up and down with W and S."

    def reset(self):
        self.cur, self.lives, self.state, self.py = 0, 3, "ready", H / 2
        self.bx, self.by, self.vx, self.vy, self.wait = W / 2, H / 2, 0, 0, 0
        self.score = getattr(self, "score", 0)

    def _serve(self):
        sp = 14 + self.cur // 5
        self.bx, self.by, self.vx, self.vy = W / 2, self.rng.randrange(300, 700), -sp, self.rng.choice([-7, 7])

    def update(self, inp):
        if "w" in inp.keys: self.py -= 18
        if "s" in inp.keys: self.py += 18
        self.py = min(H - 110, max(210, self.py))
        if self.state == "over":
            if "Space" in inp.pressed:
                best = self.score; self.reset(); self.score = best
            return
        if self.state == "ready":
            if "Space" in inp.pressed: self.state = "play"; self._serve()
            return
        self.bx += self.vx; self.by += self.vy
        if self.by < 130 or self.by > H - 16: self.vy = -self.vy; self.by = min(H - 16, max(130, self.by))
        if self.bx > W - 30: self.vx = -abs(self.vx)
        if self.vx < 0 and self.bx <= 90 and abs(self.by - self.py) < 110 + 16:
            sp = 14 + self.cur // 5
            self.vx = sp; self.vy = (self.by - self.py) / 110 * 12
            self.cur += 1; self.score = max(self.score, self.cur)
        if self.bx < 0:
            self.lives -= 1
            if self.lives <= 0: self.state = "over"
            else: self._serve()

    def draw(self, d):
        rect(d, 60, self.py - 100, 24, 200, (240, 240, 250))
        rect(d, W - 14, 120, 14, H - 120, (90, 90, 110))
        d.ellipse([self.bx - 16, self.by - 16, self.bx + 16, self.by + 16], fill=(255, 255, 255))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "ready": self.text(d, (540, 460), "Press Space to serve", True)
        if self.state == "over": self.text(d, (440, 460), "Out of lives - Space", True)

    def oracle(self):
        if self.state != "play": return ({"Space"} if self.rng.random() < .5 else set()), None, ()
        dy = self.by - self.py
        return ({"s"} if dy > 20 else {"w"} if dy < -20 else set()), None, ()


GAMES = {}
from .games_a import Breakout, Runner, Snake, Invaders  # noqa: E402
for cls in (Breakout, Runner, Snake, Invaders, Whack, Maze, Dodge, Pong):
    GAMES[cls.name] = cls
