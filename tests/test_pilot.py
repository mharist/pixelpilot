import io
import unittest

import numpy as np
from PIL import Image

import agent
from synth.engine import Session, W, H
from synth.games_b import GAMES
from gga.protocol import Action, tools


def frame(game):
    im = Image.open(io.BytesIO(Session(game, .1).observe().image))
    return np.asarray(im.convert("RGB").resize((400, 250))).astype(np.int16)


def play(name, seconds, seed=1):
    g = GAMES[name](seed)
    s = Session(g, seconds / 60)
    a = agent.Agent()
    spec = tools(W, H)
    obs = s.observe()
    while not s.done:
        obs = s.act(a.step(obs, spec))
    return g, a


class Segmentation(unittest.TestCase):
    def test_player_standing_on_ground_is_its_own_blob(self):
        g = GAMES["runner"](1)
        g.state = "play"
        blobs, _, _ = agent.find_objects(frame(g))
        small = [b for b in blobs if not b["big"]]
        self.assertTrue(any(abs(b["color"][2] - 255) < 40 for b in small), "blue player not separated from ground")

    def test_antialiased_edge_ring_is_not_an_object(self):
        g = GAMES["breakout"](1)
        blobs, _, _ = agent.find_objects(frame(g))
        paddle = [b for b in blobs if b["w"] > 40 and abs(b["cy"] - 240) < 12]
        self.assertEqual(len(paddle), 1)

    def test_maze_player_and_exit_are_found(self):
        blobs, _, _ = agent.find_objects(frame(GAMES["maze"](1)))
        colours = [tuple(np.round(b["color"]).astype(int)) for b in blobs if not b["big"]]
        self.assertTrue(any(c[0] > 200 and c[1] > 180 and c[2] < 100 for c in colours), "yellow player")
        self.assertTrue(any(c[1] > 180 and c[0] < 100 for c in colours), "green exit")


class Learning(unittest.TestCase):
    def test_avatar_and_controls_learned_in_dodge(self):
        g, a = play("dodge", 15)
        ctl = {k: v for k, v in a.pilot.ctl.items() if k}
        self.assertEqual(set(ctl), {"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"})
        self.assertLess(ctl["ArrowLeft"][0], -5)
        self.assertGreater(ctl["ArrowDown"][1], 5)

    def test_unknown_key_gets_name_prior_at_learned_step(self):
        g, a = play("maze", 20)
        ctl = {k: v for k, v in a.pilot.ctl.items() if k}
        self.assertEqual(set(ctl), {"a", "d", "w", "s"})
        self.assertLess(ctl["w"][1], -10)             # up is negative y at the learned step size

    def test_single_key_game_learns_jump_response(self):
        g, a = play("runner", 15)
        self.assertTrue(a.pilot.tap_only)
        self.assertTrue(a.pilot.lead_learned)

    def test_pilot_beats_idle_in_catch_game(self):
        g, a = play("breakout", 30)
        self.assertGreater(g.score, 3)


class Safety(unittest.TestCase):
    def test_specialists_do_not_create_a_pilot(self):
        a = agent.Agent()
        a.step(Session(GAMES["whack"](1), .1).observe(), tools(W, H))
        self.assertIsNone(a.pilot)                 # pointer game: no keys, no pilot

    def test_actions_always_validate(self):
        from gga.protocol import validate
        for name in GAMES:
            g = GAMES[name](2)
            s = Session(g, .3)
            a = agent.Agent()
            spec = tools(W, H)
            obs = s.observe()
            while not s.done:
                act = a.step(obs, spec)
                validate(act.tool, act.params, W, H)
                obs = s.act(act)
            self.assertEqual(s.refused, 0, name)


if __name__ == "__main__":
    unittest.main()
