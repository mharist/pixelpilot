"""Held-out set B: written after the agent was frozen, scored once. Different layouts, colours,
backgrounds and control schemes from set A on purpose."""
from .engine import Game, W, H
from .games_a import rect


class Crossing(Game):
    name, genre = "crossing", "Arcade"
    bg = (70, 74, 82)
    description = "Hop across the busy road to the far bank. Score is the number of safe crossings."
    controls = "Press Enter to start, and again after the third crash. The arrow keys hop one square at a time."
    LANES = {1: 7, 2: -9, 3: 11, 4: -6, 5: 8, 6: -10, 7: 5}

    def reset(self):
        self.cur, self.lives, self.state = 0, 3, "ready"
        self.col, self.row = 8, 8
        self.cars = []
        for r, v in self.LANES.items():
            x = self.rng.randrange(0, 600)
            while x < W + 400:
                self.cars.append([x, r, v, self.rng.choice([160, 200, 240]), self.rng.choice([(70, 130, 230), (240, 150, 40), (200, 90, 220), (240, 240, 240)])])
                x += self.rng.randrange(520, 900)
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        self.tick = getattr(self, "tick", 0) + 1
        if self.state != "play":
            if "Enter" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        if "ArrowUp" in inp.pressed: self.row = max(0, self.row - 1)
        if "ArrowDown" in inp.pressed: self.row = min(8, self.row + 1)
        if "ArrowLeft" in inp.pressed: self.col = max(0, self.col - 1)
        if "ArrowRight" in inp.pressed: self.col = min(15, self.col + 1)
        for c in self.cars:
            c[0] += c[2]
            if c[2] > 0 and c[0] > W + 300: c[0] = -c[3] - self.rng.randrange(0, 400)
            if c[2] < 0 and c[0] < -c[3] - 300: c[0] = W + self.rng.randrange(0, 400)
        fx = self.col * 100 + 15
        if self.row == 0:
            self.cur += 1; self.score = max(self.score, self.cur); self.col, self.row = 8, 8
        for x, r, v, w, _ in self.cars:
            if r == self.row and x < fx + 70 and x + w > fx + 0:
                self.lives -= 1; self.col, self.row = 8, 8
                if self.lives <= 0: self.state = "over"
                break

    def draw(self, d):
        rect(d, 0, 100, W, 100, (90, 170, 90)); rect(d, 0, 900, W, 100, (90, 170, 90))
        for r in range(1, 8): rect(d, 0, 100 + r * 100 + 48, W, 4, (200, 200, 120))
        for x, r, v, w, c in self.cars: rect(d, x, 100 + r * 100 + 15, w, 70, c)
        rect(d, self.col * 100 + 15, 100 + self.row * 100 + 15, 70, 70, (40, 220, 90) if self.state == "play" else (120, 120, 120))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "ready": self.text(d, (520, 440), "Press Enter to start", True)
        if self.state == "over": self.text(d, (480, 440), "Crashed out - Enter", True)

    def oracle(self):
        if self.state != "play": return ({"Enter"} if self.rng.random() < .5 else set()), None, ()
        fx = self.col * 100 + 15

        def clear(row, frames):
            for x, r, v, w, _ in self.cars:
                if r != row: continue
                for t in range(0, frames + 1, 2):
                    if x + v * t < fx + 70 + 30 and x + v * t + w > fx - 30: return False
            return True
        pulse = self.tick % 2 == 0
        if (self.row == 1 or clear(self.row - 1, 8)) and pulse:
            return {"ArrowUp"}, None, ()
        if not clear(self.row, 6) and pulse: return {"ArrowDown"} if self.row < 8 else set(), None, ()
        return set(), None, ()


class Catch(Game):
    name, genre = "catch", "Casual"
    bg = (30, 60, 90)
    description = "Fruit tumbles from the trees. Catch it in your basket and keep clear of the bombs. Score is the fruit caught."
    controls = "Slide the basket left and right with the A and D keys. Press Space to play again."

    def reset(self):
        self.cur, self.lives, self.state, self.t = 0, 3, "play", 0
        self.bx, self.items = 150, []
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        if self.state == "over":
            if "Space" in inp.pressed:
                best = self.score; self.reset(); self.score = best
            return
        if "a" in inp.keys: self.bx -= 18
        if "d" in inp.keys: self.bx += 18
        self.bx = min(W - 110, max(110, self.bx))
        self.t += 1
        if self.t % 22 == 0:
            self.items.append([self.rng.randrange(60, W - 60), 90, 7 + self.cur / 25, self.rng.random() < .27])
        for it in self.items: it[1] += it[2]
        keep = []
        for x, y, v, bomb in self.items:
            if 900 < y < 960 and abs(x - self.bx) < 110 + 20:
                if bomb:
                    self.lives -= 1
                    if self.lives <= 0: self.state = "over"
                else:
                    self.cur += 1; self.score = max(self.score, self.cur)
                continue
            if y < H: keep.append([x, y, v, bomb])
        self.items = keep

    def draw(self, d):
        for x, y, v, bomb in self.items:
            if bomb:
                d.ellipse([x - 32, y - 32, x + 32, y + 32], fill=(120, 40, 150)); rect(d, x - 4, y - 46, 8, 16, (220, 220, 80))
            else:
                d.ellipse([x - 27, y - 27, x + 27, y + 27], fill=(255, 140, 40))
        rect(d, self.bx - 110, 915, 220, 45, (190, 140, 80))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "over": self.text(d, (440, 460), "Game over - Space", True)

    def oracle(self):
        if self.state == "over": return ({"Space"} if self.rng.random() < .5 else set()), None, ()
        fruit = [i for i in self.items if not i[3] and i[1] < 940]
        if not fruit: return set(), None, ()
        x, y, v, _ = max(fruit, key=lambda i: i[1])
        dx = x - self.bx
        return ({"d"} if dx > 20 else {"a"} if dx < -20 else set()), None, ()


class Flap(Game):
    name, genre = "flap", "Casual"
    bg = (120, 190, 235)
    ink = (20, 30, 60)
    description = "Keep the little bird aloft and thread it through the gaps in the green pipes. Score is the pipes passed."
    controls = "Press Space to flap. The same key starts the run and begins a new one."

    def reset(self):
        self.cur, self.state = 0, "ready"
        self.y, self.vy, self.pipes, self.dist = 500.0, 0.0, [], 0.0
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        self.tick = getattr(self, "tick", 0) + 1
        if self.state == "ready":
            if "Space" in inp.pressed: self.state = "play"; self.vy = -15
            return
        if self.state == "over":
            if "Space" in inp.pressed:
                best = self.score; self.reset(); self.score = best; self.state = "play"; self.vy = -15
            return
        if "Space" in inp.pressed: self.vy = -15
        self.vy += 1.1; self.y += self.vy
        self.dist += 9
        if not self.pipes or self.pipes[-1][0] < W - 560:
            self.pipes.append([W + 20, self.rng.randrange(300, 680), False])
        for p in self.pipes:
            p[0] -= 9
            if not p[2] and p[0] + 140 < 400: p[2] = True; self.cur += 1; self.score = max(self.score, self.cur)
            if 400 - 30 < p[0] + 140 and 400 + 30 > p[0] and not (p[1] - 150 < self.y - 25 and self.y + 25 < p[1] + 150):
                self.state = "over"
        self.pipes = [p for p in self.pipes if p[0] > -200]
        if self.y > 940 or self.y < 90: self.state = "over"

    def draw(self, d):
        rect(d, 0, 960, W, 40, (110, 160, 80))
        for x, gy, _ in self.pipes:
            rect(d, x, 80, 140, gy - 150 - 80, (60, 170, 70)); rect(d, x, gy + 150, 140, 960 - gy - 150, (60, 170, 70))
        d.ellipse([370, self.y - 25, 430, self.y + 25], fill=(250, 210, 60))
        self.hud(d, f"   Best: {self.score}")
        if self.state == "ready": self.text(d, (500, 300), "Press Space", True)
        if self.state == "over": self.text(d, (470, 300), "Splat - press Space", True)

    def oracle(self):
        if self.state != "play": return ({"Space"} if self.rng.random() < .5 else set()), None, ()
        nxt = next((p for p in self.pipes if p[0] + 140 > 370), None)
        goal = nxt[1] + 40 if nxt else 520
        return ({"Space"} if self.y + self.vy * 3 > goal and self.tick % 2 == 0 else set()), None, ()


class Arena(Game):
    name, genre = "arena", "Survival"
    bg = (24, 40, 36)
    description = "Scoop up the blue gems while the red hunters close in. Score is the gems collected."
    controls = "Run around with WASD. Press R after your last life to try again."
    X0, Y0, X1, Y1 = 40, 110, W - 40, H - 40

    def reset(self):
        self.cur, self.lives, self.state = 0, 3, "play"
        self.x, self.y = W / 2, (self.Y0 + self.Y1) / 2
        self.hunters = [[self.X0 + 60, self.Y0 + 60]]
        self.gem = self._gem()
        self.score = getattr(self, "score", 0)

    def _gem(self):
        return [self.rng.randrange(self.X0 + 60, self.X1 - 60), self.rng.randrange(self.Y0 + 60, self.Y1 - 60)]

    def update(self, inp):
        if self.state == "over":
            if "r" in inp.pressed:
                best = self.score; self.reset(); self.score = best
            return
        k = inp.keys
        self.x += 12 * (("d" in k) - ("a" in k)); self.y += 12 * (("s" in k) - ("w" in k))
        self.x = min(self.X1 - 25, max(self.X0 + 25, self.x)); self.y = min(self.Y1 - 25, max(self.Y0 + 25, self.y))
        sp = 4.5 + min(self.cur, 20) * .08
        for h in self.hunters:
            dx, dy = self.x - h[0], self.y - h[1]; n = max(1.0, (dx * dx + dy * dy) ** .5)
            h[0] += dx / n * sp; h[1] += dy / n * sp
        if abs(self.x - self.gem[0]) < 45 and abs(self.y - self.gem[1]) < 45:
            self.cur += 1; self.score = max(self.score, self.cur); self.gem = self._gem()
            if self.cur % 5 == 0 and len(self.hunters) < 4: self.hunters.append([self.X0 + 60, self.Y1 - 60])
        for h in self.hunters:
            if abs(self.x - h[0]) < 50 and abs(self.y - h[1]) < 50:
                self.lives -= 1; self.x, self.y = W / 2, (self.Y0 + self.Y1) / 2
                self.hunters = [[self.X0 + 60, self.Y0 + 60]] + [[self.X1 - 60, self.Y1 - 60]] * (len(self.hunters) - 1)
                if self.lives <= 0: self.state = "over"
                break

    def draw(self, d):
        rect(d, 0, self.Y0 - 30, W, 30, (70, 90, 80)); rect(d, 0, self.Y1, W, 40, (70, 90, 80))
        rect(d, 0, self.Y0 - 30, 40, H, (70, 90, 80)); rect(d, self.X1, self.Y0 - 30, 40, H, (70, 90, 80))
        gx, gy = self.gem
        d.polygon([(gx, gy - 24), (gx + 22, gy), (gx, gy + 24), (gx - 22, gy)], fill=(80, 140, 255))
        for hx, hy in self.hunters: rect(d, hx - 28, hy - 28, 56, 56, (220, 60, 60))
        rect(d, self.x - 25, self.y - 25, 50, 50, (70, 230, 210))
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state == "over": self.text(d, (470, 460), "Caught - press R", True)

    def oracle(self):
        if self.state == "over": return ({"r"} if self.rng.random() < .5 else set()), None, ()
        best, pick = 1e18, set()
        for mv in (set(), {"a"}, {"d"}, {"w"}, {"s"}, {"a", "w"}, {"d", "w"}, {"a", "s"}, {"d", "s"}):
            dx = 12 * (("d" in mv) - ("a" in mv)); dy = 12 * (("s" in mv) - ("w" in mv))
            px, py = self.x + dx * 6, self.y + dy * 6
            cost = ((self.gem[0] - px) ** 2 + (self.gem[1] - py) ** 2) ** .5
            for hx, hy in self.hunters:
                dist = ((hx - px) ** 2 + (hy - py) ** 2) ** .5
                if dist < 260: cost += (260 - dist) * 3
            if px < self.X0 + 25 or px > self.X1 - 25 or py < self.Y0 + 25 or py > self.Y1 - 25: cost += 200
            if cost < best: best, pick = cost, mv
        return pick, None, ()


class Balloons(Game):
    name, genre = "balloons", "Casual"
    bg = (225, 235, 250)
    ink = (30, 40, 70)
    description = "Colourful balloons drift upward. Pop as many as you can, but never touch the black bombs. Score is the balloons popped."
    controls = "Click PLAY to start. Pop balloons by clicking them with the mouse. Click PLAY AGAIN after the third bomb."
    BTN = (600, 440, 400, 120)
    COLS = [(255, 120, 160), (90, 170, 255), (110, 210, 110), (255, 200, 60)]

    def reset(self):
        self.cur, self.lives, self.state, self.t = 0, 3, "menu", 0
        self.items = []
        self.score = getattr(self, "score", 0)

    def update(self, inp):
        bx, by, bw, bh = self.BTN
        if self.state in ("menu", "over"):
            if any(bx <= x < bx + bw and by <= y < by + bh for x, y, b in inp.clicks):
                best = self.score; self.reset(); self.score = best; self.state = "play"
            return
        self.t += 1
        if self.t % 26 == 0:
            self.items.append([self.rng.randrange(120, W - 120), H + 60, 5 + self.cur / 30, self.rng.random() < .22, self.rng.choice(self.COLS)])
        for it in self.items: it[1] -= it[2]
        for x, y, b in inp.clicks:
            for it in list(self.items):
                if (x - it[0]) ** 2 + (y - it[1]) ** 2 <= 62 ** 2:
                    self.items.remove(it)
                    if it[3]:
                        self.lives -= 1
                        if self.lives <= 0: self.state = "over"
                    else:
                        self.cur += 1; self.score = max(self.score, self.cur)
                    break
        self.items = [it for it in self.items if it[1] > 40]

    def draw(self, d):
        for x, y, v, bomb, c in self.items:
            if bomb:
                d.ellipse([x - 55, y - 55, x + 55, y + 55], fill=(25, 25, 35)); d.ellipse([x - 20, y - 20, x + 20, y + 20], fill=(230, 50, 50))
            else:
                d.ellipse([x - 60, y - 60, x + 60, y + 60], fill=c)
        self.hud(d, f"   Lives: {self.lives}   Best: {self.score}")
        if self.state in ("menu", "over"):
            bx, by, bw, bh = self.BTN
            rect(d, bx, by, bw, bh, (50, 110, 210))
            self.text(d, (bx + 120, by + 38), "PLAY" if self.state == "menu" else "PLAY AGAIN", fill=(255, 255, 255))

    def oracle(self):
        if self.state in ("menu", "over"):
            bx, by, bw, bh = self.BTN
            c = (bx + bw // 2, by + bh // 2)
            return set(), c, ((c[0], c[1], "left"),) if self.rng.random() < .5 else ()
        good = [i for i in self.items if not i[3] and 60 < i[1] < H - 60]
        if not good: return set(), None, ()
        it = min(good, key=lambda i: i[1])
        return set(), (it[0], it[1]), ((it[0], it[1], "left"),)


GAMES_B = {c.name: c for c in (Crossing, Catch, Flap, Arena, Balloons)}
