import io
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from gga.protocol import Observation, tools, validate
from agent import Agent, parse_brief


def observation(t, controls="", **feedback):
    data = io.BytesIO()
    Image.new("RGB", (121, 91)).save(data, "JPEG")
    return Observation(data.getvalue(), t, {"controls": controls}, frame=round(t * 20), last_action=feedback)


class PolicyTests(unittest.TestCase):
    def test_identity_blind(self):
        self.assertEqual(parse_brief({"genre": "dungeon", "game_id": "off_line"}).mode, "explore")

    def test_new_episode_replaces_memory(self):
        agent = Agent()
        agent.step(observation(9, "Press Space to start. Stay on the line"), [])
        agent.visits[(3, 2)] = 9
        response = agent.step(observation(0.2, "Press Enter to start"), [])
        self.assertEqual(response.params["key"], "Enter")
        self.assertFalse(agent.visits)
        self.assertEqual(agent.config.mode, "explore")

    def test_refused_action(self):
        agent = Agent()
        obs = observation(.2, ok=False)
        action = agent.step(obs, tools(121, 91))
        validate(action.tool, action.params, 121, 91)
        self.assertEqual(action.tool, "wait")
        self.assertTrue(action.params["release_inputs"])

    @patch("agent.text_targets", return_value=[])
    def test_blank_frames_without_ocr(self, unused):
        for brief in ("follow line", "aim with mouse", "grid with arrows", "dig and build", "use arrows"):
            with self.subTest(brief=brief):
                action = Agent().step(observation(.2, brief), tools(121, 91))
                validate(action.tool, action.params, 121, 91)
                json.dumps(action.meta)

    def test_submission_source(self):
        root = Path(__file__).resolve().parents[1]
        cells = json.loads((root / "GGA_Offline_Agent.ipynb").read_text())["cells"]
        self.assertEqual("".join(cells[1]["source"]).split("\n", 1)[1], (root / "agent.py").read_text())
        self.assertTrue("".join(cells[-1]["source"]).strip().endswith("server.run()"))
