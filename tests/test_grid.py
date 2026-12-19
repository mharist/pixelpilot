import unittest
from pathlib import Path
from unittest.mock import patch

from agent import Agent
from gga.protocol import Observation, validate


class GridFeedbackTest(unittest.TestCase):
    @patch("agent.text_targets", return_value=[])
    def test_visible_stair_and_failed_move(self, _):
        root = Path(__file__).resolve().parents[1]
        image = (root / "evidence/shared_candidate/blarglike/final.jpg").read_bytes()
        agent = Agent()
        obs = Observation(image, 1, {"controls": "Use arrow keys in a dungeon"}, frame=20)
        action = agent.step(obs, [])
        # The recorded frame visibly places the stairs one tile beneath the avatar.
        self.assertEqual(action.params["key"], "ArrowDown")
        self.assertEqual(action.meta["intent"], "stairs")
        validate(action.tool, action.params, 1600, 1000)
        cell = agent.grid_pending[2]
        obs.frame += 12
        obs.elapsed_s += .6
        action = agent.step(obs, [])
        self.assertEqual(action.meta["observed_motion"], 0)
        self.assertIn((cell, 3), agent.grid_blocked)
        self.assertNotEqual(action.params.get("key"), "ArrowDown")
        agent.reset_attempt()
        self.assertFalse(agent.grid_blocked)
        self.assertIsNone(agent.grid_pending)
