"""Replay a single agent through 32 fabricated episode boundaries with recorded practice images."""
import argparse
import io
import json
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from gga.protocol import Observation, tools, validate

project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
from agent import Agent

def run(agent=None):
    root=project/'evidence/completed/combined_four'
    cases=[
        ('off_line','Stay on the line.','Press Space to start. Arrow keys move.','track'),
        ('asteroid_capitalist','Aim at the targets.','Click Play to start. Use WASD and mouse.','aim'),
        ('blarglike','Traverse a dungeon.','Press any key to begin. Use arrow keys.','grid'),
        ('cavebots','Dig and build a base.','Click Play to start. Arrow keys scroll.','construct'),
        ('off_line','Reach the exit.','Tap the Space key to jump. Use W, A, S, D.','explore'),
        ('asteroid_capitalist','Explore the board.','Move the pointer and click.','explore'),
        ('blarglike','Rotate the tile.','[X] to rotate.','explore'),
        ('cavebots','Look around.','','explore')]
    resolutions=[(320,200),(701,427),(240,360),(800,500)]
    if agent is None:
        agent=Agent()
    counts=Counter()
    actions=Counter()
    with patch('agent.text_targets',return_value=[]):
        for size in resolutions:
            for game,goal,controls,mode in cases:
                im=Image.open(root/game/'final.jpg').resize(size)
                data=io.BytesIO()
                im.save(data,'JPEG')
                for index,elapsed in enumerate((.2,.6,1.0,1.8)):
                    feedback=({}, {'ok':True}, {'ok':False}, {'ok':True,'dropped':[{'code':'reload'}]})[index]
                    obs=Observation(data.getvalue(),elapsed,{"description":goal,"controls":controls},
                                    frame=round(elapsed*20),last_action=feedback)
                    reply=agent.step(obs,tools(*size))
                    validate(reply.tool,reply.params,*size)
                    json.dumps(reply.meta,allow_nan=False)
                    assert agent.config.mode==mode
                    if index in (0,3):
                        assert agent.attempt_steps==1
                    if index==2:
                        assert reply.tool=='wait' and reply.params['release_inputs']
                    actions[reply.tool]+=1
                counts[mode]+=1
    return {"replayed_episodes":sum(counts.values()),"calls":sum(actions.values()),"by_skill":counts,
            "actions":actions,"injected_refusals":32,"injected_reloads":32,"ocr":"disabled"}
if __name__=="__main__":
    print(json.dumps(run(),indent=2))
