"""Hand an independently detected terminal screen to the stalled-move recovery candidate."""
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from grid_message_recovery import Agent as LeadIn
from flower_stall_v2 import Agent as Candidate

class Agent(LeadIn):
    def __init__(self):
        super().__init__()
        self.policy = Candidate()
        self.restart_frame = None

    def step(self, obs, tools):
        action = super().step(obs, tools)
        if action.params.get("key") == "r":
            self.restart_frame = obs.frame
        if self.restart_frame is not None and 0 <= obs.frame - self.restart_frame <= 32:
            dest = Path(os.environ["GGA_QA_EVIDENCE"])
            (dest / f"verify_{obs.frame:05}.jpg").write_bytes(obs.image)
        return action
