"""Let the real policy enter, then idle until the title returns. Leave restart and further play to that policy."""
import io,os,sys
from pathlib import Path
import numpy as np
from PIL import Image
from gga.protocol import Action
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from agent import Agent as Policy

def title(image):
    tiny=Image.open(io.BytesIO(image)).convert('L').resize((320,200),Image.Resampling.BOX)
    return np.asarray(tiny)[6:32,38:283]>140

class Agent:
    def __init__(self):
        self.release=Policy()
        self.phase="open"
        self.last=None
        self.template=title((root/'evidence/asteroid_menu.jpg').read_bytes())
    def step(self,obs,tools):
        pixels=title(obs.image)
        ratio=(pixels & self.template).sum()/max(1,self.template.sum())
        scene="menu" if ratio>.75 else "battle"
        if self.phase=="open" and scene=="battle":
            self.phase="induced_idle"
        if self.phase=="induced_idle" and scene=="menu":
            self.phase="released"
        if self.last!=scene:
            folder=Path(os.environ['GGA_QA_EVIDENCE'])
            folder.mkdir(parents=True,exist_ok=True)
            (folder/f"{obs.frame:06}_{scene}.jpg").write_bytes(obs.image)
            self.last=scene
        act=Action("skip") if self.phase=="induced_idle" else self.release.step(obs,tools)
        act.meta.update(test_phase=self.phase,test_scene=scene)
        return act
