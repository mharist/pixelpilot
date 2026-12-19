"""Compare signed goal-distance feedback with visual-change feedback on the same observations."""
import csv,sys
from pathlib import Path
from toy_controls import run
project=Path(__file__).resolve().parents[1]
w=csv.writer(sys.stdout)
w.writerow(["scene","policy","binding","effective_presses","first_goal_decision"])
for scene,color,goal,reverse in [("original","white","green",False),("reversed","red","cyan",True)]:
    brief=f"Move the {color} player into the {goal} gate."
    for name,file in [('change','explore_feedback.py'),('distance','explore_goal_distance.py')]:
        for key in ["ArrowLeft","ArrowRight","ArrowUp","ArrowDown"]:
            effective,first,_=run(project/'experiments'/file,name,key,True,True,brief,color,goal,reverse)
            w.writerow([scene,name,key,effective,first])
