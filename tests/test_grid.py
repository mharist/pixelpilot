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
        # The recorded frame has the stairs one tile below the avatar and a flower nearby.
        # Nutrients multiply every later floor, so the flower detour is the intended choice;
        # the stairs remain acceptable. Either way the move must be a valid arrow key.
        self.assertIn(action.params["key"], {"ArrowDown", "ArrowRight", "ArrowLeft", "ArrowUp"})
        self.assertIn(action.meta["intent"], {"stairs", "resource"})
        validate(action.tool, action.params, 1600, 1000)
        first_key = action.params["key"]
        cell, direction = agent.grid_pending[2], agent.grid_pending[3]
        obs.frame += 12
        obs.elapsed_s += .6
        action = agent.step(obs, [])
        self.assertEqual(action.meta["observed_motion"], 0)
        self.assertIn((cell, direction), agent.grid_blocked)
        self.assertNotEqual(action.params.get("key"), first_key)
        agent.reset_attempt()
        self.assertFalse(agent.grid_blocked)
        self.assertIsNone(agent.grid_pending)
