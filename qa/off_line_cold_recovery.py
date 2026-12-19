"""Local induced-loss probe for Off Line. The released agent controls every reply from the restart screen onward."""
import io
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from gga.protocol import Action

project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
from agent import Agent as ReleasedAgent

def playing(jpeg):
    image=Image.open(io.BytesIO(jpeg)).convert("RGB").resize((160,160))
    r,g,b=np.asarray(image).astype(np.int16).transpose(2,0,1)
    line=((g>r+16)&(g>b+35))|((b>r+19)&(b>g+25)&(r>50))
    return bool(line.sum(0).max()>40)

class Agent:
    def __init__(self):
        self.released=ReleasedAgent()
        self.phase="open"

    def step(self,obs,tools):
        live=playing(obs.image)
        if self.phase=="open":
            self.phase="await_entry"
            action=Action("press_key",{"key":"Space"})
        elif self.phase=="await_entry" and not live:
            action=Action("skip")
        elif self.phase in ("await_entry","induce") and live:
            self.phase="induce"
            action=Action("hold_keys",{"keys":["ArrowRight"],"duration_ms":400})
        else:
            self.phase="released"
            action=self.released.step(obs,tools)
        action.meta.update(test_phase=self.phase,test_live_line=live)
        return action
