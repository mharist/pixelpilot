import io
import unittest
from unittest.mock import patch

from PIL import Image
from gga.protocol import Observation, validate
from agent import Agent, parse_brief

class BriefLanguageTests(unittest.TestCase):
    def test_no_key_from_word_ending(self):
        self.assertEqual(parse_brief({"controls":"Use arrows to jump."}).tap,"")

    def test_goal_cannot_invent_a_control(self):
        b=parse_brief({"description":"Use arrows as a currency and stay alive online.", "controls":"Mouse to move."})
        self.assertEqual((b.mode,b.directions),("explore",()))

    def test_spaced_controls(self):
        b=parse_brief({"controls":"Use W, A, S, D. Tap the Space key to jump."})
        self.assertEqual(b.directions,("a","d","w","s"))
        self.assertEqual(b.tap,"Space")

    def test_bracketed_key_and_binding(self):
        self.assertEqual(parse_brief({"controls":"[X] to rotate"}).tap,"x")
        self.assertEqual(parse_brief({"controls":"Enter - Start"}).opener,"Enter")

    @patch("agent.text_targets",return_value=[])
    def test_click_restart_is_never_sent_as_a_key(self,_):
        data=io.BytesIO()
        Image.new("RGB",(160,120)).save(data,"JPEG")
        for goal in ("Follow the line","Explore a dungeon"):
            a=Agent()
            for i in range(1,6):
                action=a.step(Observation(data.getvalue(),i,{"description":goal,"controls":"Click Play to start. Use arrow keys."},frame=20*i),[])
                validate(action.tool,action.params,160,120)
