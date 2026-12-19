"""Synthetic regression: one unknown key advances the sprite toward the visible gate."""
import importlib.util
import io
from pathlib import Path
import sys
from unittest.mock import patch

from PIL import Image,ImageDraw
from gga.protocol import Observation,validate

def run(path,name,effective_key,animation,decoy=False,description="Reach the gate.",actor_color="white",gate_color="green",reverse=False):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    agent=m.Agent()
    x=140 if reverse else 10
    reached=None
    effective=0
    changes=[]
    lamp=False
    decoy_key="ArrowRight" if effective_key=="ArrowLeft" else "ArrowLeft"
    with patch.object(m,"text_targets",return_value=[]):
        for tick in range(120):
            im=Image.new("RGB",(160,120),"#14212c")
            d=ImageDraw.Draw(im)
            gate_x=2 if reverse else 145
            d.rectangle((gate_x,30,gate_x+13,75),fill=gate_color)
            d.rectangle((x,40,x+10,65),fill=actor_color)
            if animation:
                shade = 25 if tick % 9 < 4 else 180
                d.rectangle((30,0,120,22),fill=(shade,shade,shade))
            if decoy:
                # This controllable lamp competes with the avatar for the visual-change proxy.
                d.rectangle((9,83,32,103),fill="white" if lamp else "#14212c")
            buf=io.BytesIO();im.save(buf,"JPEG")
            obs=Observation(buf.getvalue(),(tick+1)*.2,
                    {"description":description,"controls":"Use the arrow keys."},
                    frame=(tick+1)*4,last_action={"ok":True} if tick else {})
            action=agent.step(obs,[])
            validate(action.tool,action.params,160,120)
            if action.tool=="sequence":
                key=action.params["steps"][0]["keys"][0]
                if decoy and key==decoy_key:
                    lamp=not lamp
                if key==effective_key:
                    effective+=1
                    x+= -4 if reverse else 4
                    if (x<=12 if reverse else x>=138):
                        if reached is None:reached=tick+1
                        x=140 if reverse else 10
            if "observed_change" in action.meta:changes.append(action.meta["observed_change"])
    return effective,reached,len(changes)

if __name__=="__main__":
    import csv
    project = Path(__file__).resolve().parents[1]
    writer = csv.writer(sys.stdout)
    writer.writerow(["policy","effective_key","animation","controllable_lamp","effective_presses","first_goal_decision","feedback_samples"])
    for key in ("ArrowLeft","ArrowRight","ArrowUp","ArrowDown"):
        for animation,decoy in ((False,False),(True,False),(True,True)):
            for name,file in [("cycle","flower_and_brief.py"),("global_change","explore_global_change.py"),("local_change","explore_feedback.py")]:
                values = run(project/"experiments"/file,name,key,animation,decoy)
                writer.writerow([name,key,animation,decoy,*values])
