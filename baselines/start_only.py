from gga.protocol import Action

class Agent:
    """Frozen Off Line comparator: send its opening Space once per episode."""
    def __init__(self):
        self.last = float("inf")

    def step(self, obs, tools):
        first = obs.elapsed_s < self.last or (obs.elapsed_s == self.last and not obs.last_action)
        self.last = obs.elapsed_s
        if first:
            return Action("press_key", {"key": "Space"})
        return Action("skip")
