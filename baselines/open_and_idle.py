"""One first-attempt opener for each published control style, frozen for paired QA."""
import io

import numpy as np
from PIL import Image
from scipy import ndimage
from gga.protocol import Action


class Agent:
    def __init__(self):
        self.last = float("inf")
        self.sent = False

    def step(self, obs, tools):
        if obs.elapsed_s < self.last or (obs.elapsed_s == self.last and not obs.last_action):
            self.sent = False
        self.last = obs.elapsed_s
        if self.sent:
            return Action("skip")
        controls = obs.info.get("controls", "").lower()
        if "click play" not in controls:
            self.sent = True
            return Action("press_key", {"key": "Space"})
        image = Image.open(io.BytesIO(obs.image))
        width, height = image.size
        size = (max(1, width//4), max(1, height//4))
        image.draft("RGB", size)
        array = np.asarray(image.convert("RGB").resize(size)).astype(np.int16)
        red, green, blue = array.transpose(2, 0, 1)
        mask = (red > 14) & (red < 75) & (green > red) & (blue >= green) & (blue < 100)
        labels, _ = ndimage.label(mask)
        buttons = []
        for box in ndimage.find_objects(labels):
            sy, sx = box
            w, h = sx.stop-sx.start, sy.stop-sy.start
            x = (sx.start+sx.stop)/2
            if size[0]*.12 < w < size[0]*.64 and size[1]*.025 < h < size[1]*.16:
                if 2.1 < w/h < 12 and abs(x-size[0]/2) < size[0]*.05:
                    buttons.append((sy.start, x, (sy.start+sy.stop)/2))
        if not buttons:
            return Action("skip")
        _, x, y = min(buttons)
        self.sent = True
        return Action("click", {"x": round(x*width/size[0]), "y": round(y*height/size[1])})
