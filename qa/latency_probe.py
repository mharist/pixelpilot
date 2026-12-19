"""Local scheduler experiment. An intentionally late observation-dependent action expires after 200 ms."""
import time
from gga.protocol import Action

class Agent:
    def __init__(self):
        self.turn=0

    def step(self,obs,tools):
        if self.turn==0:
            self.turn+=1
            return Action("press_key",{"key":"Space"},meta={"probe_open":True})
        delay=(0,50,150,300)[(self.turn-1)%4]
        self.turn+=1
        start=time.perf_counter()
        if delay:
            time.sleep(delay/1000)
        spent=(time.perf_counter()-start)*1000
        # The probe's fixed decision expires before delivery if it has already aged a grid interval.
        action=Action("skip") if spent>=200 else Action("press_key",{"key":"ArrowLeft","hold_ms":50})
        action.meta.update(delay_ms=delay,work_ms=round(spent,1),expired=spent>=200,source_frame=obs.frame)
        return action
