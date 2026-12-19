from gga.protocol import Action

class Agent:
    def step(self, obs, tools):
        return Action("skip")
