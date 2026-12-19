"""Induce battery exhaustion with repeated left moves; hand the first visible terminal prompt to the release."""
import io,os,subprocess,sys
from pathlib import Path
from PIL import Image
from gga.protocol import Action
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from agent import Agent as Policy

def terminal(image):
    image=Image.open(io.BytesIO(image)).convert('L')
    w,h=image.size
    image=image.crop((0,int(h*.60),int(w*.62),int(h*.80)))
    buf=io.BytesIO()
    image.save(buf,'PNG')
    try:
        result=subprocess.run(['tesseract','stdin','stdout','--psm','11'],input=buf.getvalue(),
                              capture_output=True,timeout=1,check=False)
    except (subprocess.TimeoutExpired,OSError):
        return False
    text=result.stdout.decode(errors='replace').lower()
    return 'restart' in text or 'mission success' in text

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
