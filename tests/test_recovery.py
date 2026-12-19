import unittest
from unittest.mock import patch
from pathlib import Path
from agent import Agent
from gga.protocol import Observation, validate

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]
        self.image=(root/"evidence/shared_candidate/blarglike/final.jpg").read_bytes()
        self.info={"controls":"Press Space to start. Arrow keys in a dungeon."}
        self.agent=Agent()
        self.act(.2,{})
        self.act(.8,{"ok":True})
        self.assertIsNotNone(self.agent.grid_pending)

    def act(self, elapsed, feedback):
        obs=Observation(self.image,elapsed,self.info,frame=round(20*elapsed),last_action=feedback)
        with patch("agent.text_targets",return_value=[]):
            action=self.agent.step(obs,[])
        validate(action.tool,action.params,1600,1000)
        return action

    def test_failed_input_is_not_evidence_of_a_wall(self):
        self.agent.pending_dx=3
        action=self.act(1.0,{"ok":True,"dropped":[{"code":"input_failed"}]})
        self.assertTrue(action.params["release_inputs"])
        self.assertIsNone(self.agent.grid_pending)
        self.assertEqual(self.agent.pending_dx,0)
        self.act(1.6,{"ok":True})
        self.assertFalse(self.agent.grid_blocked)

    def test_reload_and_relaunch_reopen_cleanly(self):
        for i,code in enumerate(("reload","relaunch")):
            self.agent.grid_blocked.add(((1,2),3))
            act=self.act(2+i,{"ok":True,"dropped":[{"code":code}]})
            self.assertEqual((act.tool,act.params["key"]),("press_key","Space"))
            self.assertFalse(self.agent.grid_blocked)
            self.assertIsNone(self.agent.grid_pending)
