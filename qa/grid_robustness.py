"""Probe the grounded stair decision under controlled image changes; run with harness on PYTHONPATH."""
import csv
import io
import sys
from pathlib import Path

from PIL import Image, ImageEnhance
from gga.protocol import Observation

project = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
from agent import Agent


def main():
    image = Image.open(project / "evidence/shared_candidate/blarglike/final.jpg").convert("RGB")
    variants = {
        "original": image,
        "brightness_80": ImageEnhance.Brightness(image).enhance(.8),
        "brightness_120": ImageEnhance.Brightness(image).enhance(1.2),
        "contrast_80": ImageEnhance.Contrast(image).enhance(.8),
        "saturation_50": ImageEnhance.Color(image).enhance(.5),
        "resize_75": image.resize((1200,750)),
        "resize_50": image.resize((800,500)),
        "jpeg_quality_40": image,
    }
    out = csv.writer(sys.stdout)
    out.writerow(["variant","tool","key","intent","expected_key","passed"])
    for name,frame in variants.items():
        data = io.BytesIO()
        frame.save(data,"JPEG",quality=40 if name=="jpeg_quality_40" else 92)
        agent = Agent()
        brief = {"controls":"Use arrow keys for one grid step in the dungeon"}
        # Start inside a live dungeon; suppress generic menu OCR during this isolated test.
        from agent import parse_brief
        agent.config = parse_brief(brief)
        agent.reset_attempt()
        agent.opened = True
        agent.last = .2
        action = agent.step(Observation(data.getvalue(),1,brief,frame=20),[])
        out.writerow([name,action.tool,action.params.get("key"),action.meta.get("intent"),
                      "ArrowDown",action.params.get("key")=="ArrowDown" and action.meta.get("intent")=="stairs"])


if __name__ == "__main__":
    main()
