"""Locate visible defeat headings in a Cavebots video. Read attempt duration on the saved frames."""
import argparse
import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

RATE = 5
WIDTH, HEIGHT = 160, 90


def scan(video, reference, out):
    out.mkdir(parents=True,exist_ok=True)
    # Compare the fixed heading region only. Bright letters and a dark surround are required.
    def heading(image):
        return image[23:33,62:98]
    with Image.open(reference) as im:
        template=heading(np.asarray(im.convert("L").resize((WIDTH,HEIGHT),Image.Resampling.BOX))).astype(float)
    template-=template.mean()
    energy=float(np.linalg.norm(template))
    if energy<50:
        raise ValueError("Reference is missing the defeat heading.")
    cmd=["ffmpeg","-v","error","-threads","2","-i",str(video),"-vf",
         f"fps={RATE},scale={WIDTH}:{HEIGHT}:flags=area","-threads","1","-pix_fmt","gray","-f","rawvideo","-"]
    segments=[]
    active=None
    index=0
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        while raw:=proc.stdout.read(WIDTH*HEIGHT):
            if len(raw)!=WIDTH*HEIGHT:
                raise RuntimeError("Truncated video sample")
            a=np.frombuffer(raw,np.uint8).reshape((HEIGHT,WIDTH))
            patch=heading(a).astype(float)
            patch-=patch.mean()
            corr=float(np.sum(template*patch)/max(1.,energy*np.linalg.norm(patch)))
            match=corr>.87 and a[:12,:].mean()<12
            if match and active is None:
                active={"first_video_s":index/RATE,"last_video_s":index/RATE,"peak":corr,"best_video_s":index/RATE}
                segments.append(active)
            if match:
                active["last_video_s"]=index/RATE
                if corr>active["peak"]:
                    active.update(peak=corr,best_video_s=index/RATE)
            else:
                active=None
            index+=1
        if proc.wait():
            raise RuntimeError("Video decoding failed")
    for j,s in enumerate(segments):
        target=out/f"defeat_{j+1:02}.png"
        subprocess.run(["ffmpeg","-v","error","-ss",str(s["best_video_s"]),"-i",str(video),
                        "-frames:v","1","-threads","1","-y",str(target)],check=True)
        s["image"]=target.name
    report={"video":video.name,"sample_hz":RATE,"samples":index,"matches":segments}
    (out/"matches.json").write_text(json.dumps(report,indent=2))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path)
    p.add_argument("reference",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    print(json.dumps(scan(args.video,args.reference,args.output),indent=2))
