"""Compare menu decisions against human-labeled live frames and both Cavebots menu states."""
import importlib.util
import json
from pathlib import Path
import sys
from gga.protocol import Observation, validate
from PIL import Image

root=Path(__file__).resolve().parents[1]
frames=root/'evidence/menu'
brief={"description":"Dig and build underground","controls":"Click Play to start. Arrow keys scroll."}

def evaluate(source,name):
    spec=importlib.util.spec_from_file_location(name,source)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    items=[(p,"live") for p in sorted(frames.glob('live_*.jpg'))]
    items.extend([(frames/'opening.jpg','opening'),(root/'evidence/cave_defeat_reference.jpg','defeat')])
    for image,label in items:
        agent=module.Agent()
        agent.config=module.parse_brief(brief)
        agent.reset_attempt()
        agent.last=8
        agent.opened=True
        obs=Observation(image.read_bytes(),10,brief,frame=200)
        a=agent.step(obs,[])
        w,h=Image.open(image).size
        validate(a.tool,a.params,w,h)
        button=a.meta.get('intent')=='select menu button'
        y=a.params.get("y",0)/h
        x=a.params.get("x",0)/w
        if label=="live":
            correct=not button
        else:
            low,high=(.30,.44) if label=="opening" else (.60,.73)
            correct=button and low<y<high and .25<x<.75
        yield dict(policy=name,image=image.name,expected=label,choice=a.meta.get('intent'),correct=correct)

if __name__=='__main__':
    rows=[]
    for name,source in [('release',root/'agent.py'),('candidate',root/'experiments/menu_context.py')]:
        rows.extend(evaluate(source,name))
    print(json.dumps(rows,indent=2))
    assert all(row['correct'] for row in rows if row['policy']=='candidate')
