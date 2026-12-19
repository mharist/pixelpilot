"""Synthetic games, part 1: breakout, runner, snake, invaders."""
from collections import deque

from .engine import Game, W, H


def rect(d, x, y, w, h, c):
    d.rectangle([int(x), int(y), int(x + w) - 1, int(y + h) - 1], fill=c)


class Breakout(Game):
    name, genre = "breakout", "Arcade"
    description = "Bounce the ball off your paddle to smash every brick. Score is the number of bricks broken."
    controls = "Press Space to launch the ball, and again after the game ends. Use the left and right arrow keys to move the paddle."

    def reset(self):
        self.cur, self.lives, self.state = 0, 3, "ready"
        self.px = W / 2
        self.bricks = [(100 + c * 140, 150 + r * 44) for r in range(5) for c in range(10)]
        self.speed = 13.0
        self.bx, self.by, self.vx, self.vy = self.px, 900, 0, 0
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        if "ArrowLeft" in inp.keys: self.px -= 20
        if "ArrowRight" in inp.keys: self.px += 20
        self.px = min(W - 110, max(110, self.px))
        if self.state == "over":
            if "Space" in inp.pressed:
                best = self.score; self.reset(); self.score = best
            return
        if self.state == "ready":
            self.bx, self.by = self.px, 900
            if "Space" in inp.pressed:
                self.state, self.vx, self.vy = "play", self.rng.choice([-5, 5]), -self.speed
            return
        self.bx += self.vx; self.by += self.vy
        if self.bx < 14 or self.bx > W - 14: self.vx = -self.vx; self.bx = min(W - 14, max(14, self.bx))
        if self.by < 14: self.vy = abs(self.vy)
        if self.vy > 0 and 912 <= self.by + 14 <= 950 and abs(self.bx - self.px) < 110 + 14:
            off = (self.bx - self.px) / 110
            self.vx = off * 9; self.vy = -max(8.0, (self.speed ** 2 - self.vx ** 2) ** .5)
        for b in self.bricks:
            if b[0] - 14 < self.bx < b[0] + 134 and b[1] - 14 < self.by < b[1] + 54:
                self.bricks.remove(b); self.cur += 1
                self.score = max(self.score, self.cur)
                self.vy = -self.vy
                break
        if not self.bricks:
            self.speed += 2
            self.bricks = [(100 + c * 140, 150 + r * 44) for r in range(5) for c in range(10)]
            self.state = "ready"
        if self.by > H:
            self.lives -= 1
            self.state = "over" if self.lives <= 0 else "ready"

    def draw(self, d):
        for i, (x, y) in enumerate(self.bricks):
            rect(d, x, y, 134, 38, [(220, 70, 70), (230, 150, 50), (230, 220, 60), (80, 200, 90), (70, 140, 230)][(y - 150) // 44])
        rect(d, self.px - 110, 930, 220, 24, (230, 230, 240))
        d.ellipse([self.bx - 14, self.by - 14, self.bx + 14, self.by + 14], fill=(255, 255, 255))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "over": self.text(d, (520, 500), "Game over - press Space", True)
        elif self.state == "ready": self.text(d, (560, 600), "Press Space to launch", False)

    def oracle(self):
        if self.state in ("ready", "over"): return ({"Space"} if self.rng.random() < .5 else set()), None, ()
        dx = self.bx - self.px
        return ({"ArrowRight"} if dx > 12 else {"ArrowLeft"} if dx < -12 else set()), None, ()


class Runner(Game):
    name, genre = "runner", "Platformer"
    description = "Run as far as you can, leaping over the red blocks. Score is the distance covered in metres."
    controls = "Press Space to start, to jump, and to try again after a crash."

    def reset(self):
        self.cur, self.state, self.t = 0, "ready", 0
        self.y, self.vy, self.dist, self.speed = 0.0, 0.0, 0.0, 14.0
        self.obs = []
        self.next_gap = 700
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        if self.state == "ready":
            if "Space" in inp.pressed: self.state = "play"
            return
        if self.state == "over":
            if "Space" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        on_ground = self.y <= 0
        if on_ground and ("Space" in inp.pressed or "ArrowUp" in inp.pressed): self.vy = 31
        self.y = max(0, self.y + self.vy); self.vy -= 2.2
        if self.y == 0: self.vy = 0
        self.speed = 14 + self.dist / 4000
        self.dist += self.speed
        for o in self.obs: o[0] -= self.speed
        self.obs = [o for o in self.obs if o[0] > -120]
        self.next_gap -= self.speed
        if self.next_gap <= 0:
            self.obs.append([W + 40, self.rng.choice([60, 80, 100]), self.rng.choice([70, 100, 130])])
            self.next_gap = self.rng.randrange(520, 950)
        for x, w, h in self.obs:
            if 300 < x + w and x < 360 and self.y < h - 8: self.state = "over"
        self.cur = int(self.dist / 100); self.score = max(self.score, self.cur)

    def draw(self, d):
        rect(d, 0, 800, W, 200, (60, 90, 60))
        for x, w, h in self.obs: rect(d, x, 800 - h, w, h, (220, 60, 60))
        rect(d, 300, 800 - 90 - self.y, 60, 90, (90, 170, 255))
        self.hud(d, f"   Best: {self.score}")
        if self.state == "ready": self.text(d, (520, 300), "Press Space to start", True)
        if self.state == "over": self.text(d, (480, 300), "Crashed - press Space", True)

    def oracle(self):
        if self.state in ("ready", "over"): return ({"Space"} if self.rng.random() < .5 else set()), None, ()
        for x, w, h in self.obs:
            if 360 < x + w and x - 360 < self.speed * 11 and x > 200 and self.y <= 0:
                return {"Space"}, None, ()
        return set(), None, ()


class Snake(Game):
    name, genre = "snake", "Arcade"
    description = "Guide the snake to eat as much food as you can without hitting a wall or yourself. Score is the number of pieces eaten."
    controls = "Press any key to begin. Steer with the arrow keys. Press Enter to play again after a crash."
    C, X0, Y0, NX, NY = 40, 0, 120, 40, 22

    def reset(self):
        self.cur, self.state = 0, "ready"
        self.body = [(20, 11), (19, 11), (18, 11)]
        self.dir, self.want = (1, 0), (1, 0)
        self.food = self._food()
        self.t = 0
        self.score = getattr(self, "score", 0)

    def _food(self):
        free = [(x, y) for x in range(self.NX) for y in range(self.NY) if (x, y) not in getattr(self, "body", [])]
        return self.rng.choice(free)

    def update(self, inp):
        if self.state == "ready":
            if inp.pressed: self.state = "play"
            return
        if self.state == "over":
            if "Enter" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        for k, v in (("ArrowLeft", (-1, 0)), ("ArrowRight", (1, 0)), ("ArrowUp", (0, -1)), ("ArrowDown", (0, 1))):
            if k in inp.pressed or (k in inp.keys and self.want == self.dir and v != self.dir):
                if (v[0] + self.dir[0], v[1] + self.dir[1]) != (0, 0): self.want = v
        self.t += 1
        if self.t % 4: return
        self.dir = self.want
        hx, hy = self.body[0][0] + self.dir[0], self.body[0][1] + self.dir[1]
        if not (0 <= hx < self.NX and 0 <= hy < self.NY) or (hx, hy) in self.body[:-1]:
            self.state = "over"; return
        self.body.insert(0, (hx, hy))
        if (hx, hy) == self.food:
            self.cur += 1; self.score = max(self.score, self.cur); self.food = self._food()
        else:
            self.body.pop()

    def draw(self, d):
        rect(d, 0, self.Y0 - 4, W, 4, (90, 90, 110))
        fx, fy = self.food
        rect(d, fx * 40 + 6, self.Y0 + fy * 40 + 6, 28, 28, (230, 60, 60))
        for i, (x, y) in enumerate(self.body):
            rect(d, x * 40 + 2, self.Y0 + y * 40 + 2, 36, 36, (120, 255, 140) if i else (200, 255, 200))
        self.hud(d, f"   Best: {self.score}")
        if self.state == "ready": self.text(d, (520, 500), "Press any key", True)
        if self.state == "over": self.text(d, (420, 500), "Crashed - press Enter", True)

    def oracle(self):
        if self.state == "ready": return {"ArrowRight"}, None, ()
        if self.state == "over": return ({"Enter"} if self.rng.random() < .5 else set()), None, ()
        start, goal = self.body[0], self.food
        blocked = set(self.body[:-1])
        prev, q = {start: None}, deque([start])
        while q:
            c = q.popleft()
            if c == goal: break
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c[0] + dx, c[1] + dy)
                if 0 <= n[0] < self.NX and 0 <= n[1] < self.NY and n not in blocked and n not in prev:
                    prev[n] = c; q.append(n)
        if goal not in prev: return set(), None, ()
        c = goal
        while prev[c] != start: c = prev[c]
        step = (c[0] - start[0], c[1] - start[1])
        key = {(1, 0): "ArrowRight", (-1, 0): "ArrowLeft", (0, 1): "ArrowDown", (0, -1): "ArrowUp"}[step]
        return ({key} if self.t % 4 == 0 else set()), None, ()


class Invaders(Game):
    name, genre = "invaders", "Shooter"
    description = "Defend the bottom of the screen from the marching aliens. Score is ten points per alien destroyed."
    controls = "Press Enter to start or restart. The left and right arrow keys slide your ship; hold Space to fire."

    def reset(self):
        self.cur, self.state, self.wave = 0, "ready", 0
        self.sx, self.cool, self.bullets, self.bombs, self.t = W / 2, 0, [], [], 0
        self._wave()
        self.score = getattr(self, "score", 0)

    def _wave(self):
        self.aliens = [[200 + c * 110, 140 + r * 80] for r in range(4) for c in range(9)]
        self.dir, self.vel = 1, 3 + self.wave

    def update(self, inp):
        if self.state in ("ready", "over"):
            if "Enter" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        if "ArrowLeft" in inp.keys: self.sx -= 16
        if "ArrowRight" in inp.keys: self.sx += 16
        self.sx = min(W - 50, max(50, self.sx))
        self.cool = max(0, self.cool - 1)
        if "Space" in inp.keys and self.cool == 0:
            self.bullets.append([self.sx, 900]); self.cool = 10
        self.bullets = [[x, y - 30] for x, y in self.bullets if y > -20]
        edge = any(a[0] > W - 80 or a[0] < 40 for a in self.aliens)
        if edge:
            self.dir = -self.dir
            for a in self.aliens: a[1] += 30
        for a in self.aliens: a[0] += self.dir * self.vel
        for b in list(self.bullets):
            for a in self.aliens:
                if a[0] - 10 < b[0] < a[0] + 70 and a[1] - 10 < b[1] < a[1] + 50:
                    self.aliens.remove(a); self.bullets.remove(b)
                    self.cur += 10; self.score = max(self.score, self.cur); break
        self.t += 1
        if self.t % 30 == 0 and self.aliens:
            a = self.rng.choice(self.aliens); self.bombs.append([a[0] + 30, a[1] + 50])
        self.bombs = [[x, y + 11] for x, y in self.bombs if y < H]
        if any(abs(x - self.sx) < 45 and y > 905 for x, y in self.bombs) or any(a[1] > 850 for a in self.aliens):
            self.state = "over"
        if not self.aliens: self.wave += 1; self._wave()

    def draw(self, d):
        for x, y in self.aliens: rect(d, x, y, 60, 40, (110, 230, 110))
        for x, y in self.bullets: rect(d, x - 3, y, 6, 24, (255, 255, 120))
        for x, y in self.bombs: rect(d, x - 5, y, 10, 24, (255, 120, 60))
        rect(d, self.sx - 40, 910, 80, 40, (90, 170, 255))
        self.hud(d, f"   Best: {self.score}")
        if self.state == "ready": self.text(d, (520, 500), "Press Enter to start", True)
        if self.state == "over": self.text(d, (440, 500), "Overrun - press Enter", True)

    def oracle(self):
        if self.state != "play": return ({"Enter"} if self.rng.random() < .5 else set()), None, ()
        if not self.aliens: return set(), None, ()
        tgt = max(self.aliens, key=lambda a: a[1])
        dx = tgt[0] + 30 - self.sx
        keys = {"Space"}
        if dx > 14: keys.add("ArrowRight")
        elif dx < -14: keys.add("ArrowLeft")
        return keys, None, ()
