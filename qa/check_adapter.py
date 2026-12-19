"""Exercise Kaggle's actual agent-loading and predict functions without a transport."""
import argparse
from dataclasses import asdict
import importlib
import json
import os
from pathlib import Path
import sys
from types import ModuleType


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset",type=Path,required=True)
    parser.add_argument("--project",type=Path,default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root=args.dataset.resolve()
    project=args.project.resolve()
    sys.path.insert(0,str(root))
    os.environ["GGA_ROOT"]=str(root)
    # This process never creates a socket. Only the imported transport base is replaced.
    package=ModuleType("kaggle_evaluation")
    package.__path__=[str(root/"kaggle_evaluation")]
    sys.modules[package.__name__]=package
    core=importlib.import_module("kaggle_evaluation.core")
    stub=ModuleType("kaggle_evaluation.core.templates")
    stub.InferenceServer=object
    sys.modules[stub.__name__]=stub
    core.templates=stub
    from kaggle_evaluation.gga import gga_inference_server as server
    from gga.protocol import tools, validate
    server._agent=server._load_agent(project)
    assert server.predict({"ping":True}) == {"ready":True}
    frame=(project/"evidence/shared_candidate/blarglike/final.jpg").read_bytes()
    request={"observation":{"image":frame,"elapsed_s":0.2,"frame":4,
                            "frames":[[0.2,frame]],"history":None,
                            "info":{"description":"Explore a dungeon", "controls":"Press any key to begin. Use arrow keys."}},
             "tools":[asdict(t) for t in tools(1600,1000)]}
    r=server.predict(request)
    assert r["tool"]=="press_key" and r["params"]["key"]=="Space" and "error" not in r["meta"],r
    request["observation"].update(elapsed_s=1.6,frame=32,last_action={"ok":True})
    r=server.predict(request)
    validate(r["tool"],r["params"],1600,1000)
    assert r["meta"]["skill"]=="grid" and "error" not in r["meta"],r
    print(json.dumps({"transport":"stand-in; direct predict calls","ready":True,"opener":"Space",
                      "second_tool":r["tool"],"second_key":r["params"].get("key"),"error":False}))


if __name__=="__main__":
    main()
