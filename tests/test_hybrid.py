import unittest

import hybrid
from reward import RewardReader
from synth.engine import Session, W, H
from synth.games_b import GAMES
from synth.sim_drex import SimDrex
from gga.protocol import tools


def run(game, agent, seconds):
    s = Session(game, seconds / 60)
    sp = tools(W, H)
    obs = s.observe()
    while not s.done:
        obs = s.act(agent.step(obs, sp))
    return s


class RewardReaderTests(unittest.TestCase):
    def test_reads_a_score_like_field_and_ignores_flat_numbers(self):
        g = GAMES["breakout"](1)
        rr = RewardReader(sync=True)
        import agent
        a = agent.Agent()
        s = Session(g, .6)
        sp = tools(W, H)
        obs = s.observe()
        while not s.done:
            rr.submit(obs.image, obs.elapsed_s)
            obs = s.act(a.step(obs, sp))
        self.assertTrue(rr.fields())
        self.assertGreater(rr.reward_between(0, 40), 0)

    def test_no_progress_means_no_reliable_field(self):
        rr = RewardReader(sync=True)
        g = GAMES["snake"](1)
        s = Session(g, .3)
        obs = s.observe()
        from gga.protocol import Action
        while not s.done:
            rr.submit(obs.image, obs.elapsed_s)
            obs = s.act(Action("skip", {}))
        self.assertIsNone(rr.reward_between(0, 20))


class HybridTests(unittest.TestCase):
    def test_without_a_model_it_is_the_reflex_agent(self):
        g = GAMES["breakout"](1)
        a = hybrid.Agent(drex=None, sync_reward=True)
        a.drex = None
        s = run(g, a, 20)
        self.assertEqual(s.refused, 0)
        self.assertEqual({x[1] for x in a.log}, {"reflex"})

    def test_both_policies_get_tried_and_nothing_is_refused(self):
        g = GAMES["breakout"](1)
        a = hybrid.Agent(drex=SimDrex(g, "random", 1), sync_reward=True)
        s = run(g, a, 110)
        self.assertEqual(s.refused, 0)
        self.assertEqual({x[1] for x in a.log}, {"reflex", "drex"})

    def test_a_crashing_model_cannot_crash_the_agent(self):
        class Broken:
            def reset(self): pass
            def observe(self, obs): raise RuntimeError("boom")
            def poll(self): raise RuntimeError("boom")
        g = GAMES["breakout"](1)
        a = hybrid.Agent(drex=Broken(), sync_reward=True)
        s = run(g, a, 60)
        self.assertEqual(s.refused, 0)


if __name__ == "__main__":
    unittest.main()
