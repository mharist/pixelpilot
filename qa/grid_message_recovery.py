"""Induce battery exhaustion with repeated left moves; hand the first visible terminal prompt to the release."""
import io,os,subprocess,sys
from pathlib import Path
from PIL import Image
from gga.protocol import Action
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
sys.path.insert(0,str(root/"experiments"))
from grid_message import Agent as Policy
import numpy as np

def message_strip(data):
    image=Image.open(io.BytesIO(data)).convert("RGB")
    w,h=image.size
    crop=image.crop((round(w*.04),round(h*.674),round(w*.45),round(h*.708)))
    rgb=np.asarray(crop.resize((660,34))).astype(np.int16)
    return (rgb.min(2)>150)&(rgb.max(2)-rgb.min(2)<45)

REFERENCE=message_strip((root/"evidence/grid_defeat_reference.jpg").read_bytes())

def terminal(image):
    actual=message_strip(image)
    return np.count_nonzero(actual&REFERENCE)/max(1,np.count_nonzero(actual|REFERENCE))>.75

class Agent:
    def __init__(self):
        self.policy=Policy()
        self.phase="open"
        self.last=-100
        self.moves=0

    def step(self,obs,tools):
        if self.phase=="open":
            action=self.policy.step(obs,tools)
            self.phase="induce"
        elif self.phase=="induce":
            if self.moves>=42 and self.frame_to_check(obs):
                dest=Path(os.environ["GGA_QA_EVIDENCE"])
                dest.mkdir(parents=True,exist_ok=True)
                (dest/f"{obs.frame:05}_probe.jpg").write_bytes(obs.image)
                if terminal(obs.image):
                    self.phase="released"
            if self.phase=="released":
                action=self.policy.step(obs,tools)
            elif obs.frame-self.last>=9:
                self.last=obs.frame
                self.moves+=1
                action=Action("press_key",{"key":"ArrowLeft","hold_ms":50})
            else:
                action=Action("skip")
        else:
            action=self.policy.step(obs,tools)
            if (action.tool=="press_key" and action.params.get("key")=="r") or obs.frame-self.last>80:
                dest=Path(os.environ['GGA_QA_EVIDENCE'])
                (dest/f"{obs.frame:05}_after.jpg").write_bytes(obs.image)
                self.last=obs.frame
        action.meta.update(test_phase=self.phase,test_moves=self.moves)
        return action

    def frame_to_check(self,obs):
        return self.moves%4==2 and obs.frame-self.last>=9
