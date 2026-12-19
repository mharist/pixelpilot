"""Use the release to open Cavebots, idle until a visible defeat, then return control to the same instance."""
import io,os,sys
from pathlib import Path
import numpy as np
from PIL import Image
from gga.protocol import Action
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from agent import Agent as Policy

def signature(data):
    im=Image.open(io.BytesIO(data)).convert('L').resize((160,90),Image.Resampling.BOX)
    return np.asarray(im).astype(float)

class Agent:
    def __init__(self):
        self.policy=Policy()
        self.phase="opening"
        self.last_scene=None
        self.heading=signature((root/'evidence/cave_defeat_reference.jpg').read_bytes())[23:33,62:98]
        self.heading-=self.heading.mean()

    def step(self,obs,tools):
        arr=signature(obs.image)
        if arr[:12,:].mean()>12:
            scene="battle"
        else:
            patch=arr[23:33,62:98].copy()
            patch-=patch.mean()
            corr=(patch*self.heading).sum()/max(1.,np.linalg.norm(patch)*np.linalg.norm(self.heading))
            scene="defeat" if corr>.87 else "menu"
        if self.phase=="opening" and scene=="battle":
            self.phase="induced_idle"
        if self.phase=="induced_idle" and scene=="defeat":
            self.phase="released"
        if scene!=self.last_scene:
            folder=Path(os.environ['GGA_QA_EVIDENCE'])
            folder.mkdir(parents=True,exist_ok=True)
            (folder/f"{obs.frame:06}_{scene}.jpg").write_bytes(obs.image)
            self.last_scene=scene
        action=Action("skip") if self.phase=="induced_idle" else self.policy.step(obs,tools)
        action.meta.update(test_phase=self.phase,test_scene=scene)
        return action
