"""Read sampled live Off Line counters from the recorded video. Missing or ambiguous digits stay blank."""
import argparse
import csv
import io
import json
import re
import subprocess
from pathlib import Path
from PIL import Image

def sample(root,out):
    episode=json.loads((root/'episode.json').read_text())
    if episode['game']!='off_line':
        raise ValueError('This counter reader is for Off Line.')
    rows=[json.loads(x) for x in (root/'steps.jsonl').read_text().splitlines()]
    video=next((root/'video').glob('*.webm'))
    out.mkdir(parents=True,exist_ok=True)
    with (out/'hud_samples.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=['game_s','video_s','reading','image'])
        writer.writeheader()
        for t in range(20,int(episode['elapsed_s'])+1,20):
            row=min(rows,key=lambda r:abs(r['elapsed_s']-t))
            when=row['action_sent_wall_s']-episode['video_start_s']
            result=subprocess.run(['ffmpeg','-loglevel','error','-ss',str(when),'-i',str(video),
                                  '-frames:v','1','-vf','crop=120:66:55:54,scale=360:198',
                                  '-threads','1','-c:v','png','-f','image2pipe','-'],capture_output=True,check=True)
            if not result.stdout:
                writer.writerow(dict(game_s=t,video_s=when))
                continue
            img=Image.open(io.BytesIO(result.stdout)).convert('RGB')
            mask=Image.new('L',img.size)
            mask.putdata([0 if b>160 and b>r*1.5 and g>r*1.25 else 255 for r,g,b in img.getdata()])
            raw=io.BytesIO();mask.save(raw,'PNG')
            proc=subprocess.run(['tesseract','stdin','stdout','--psm','7','-c','tessedit_char_whitelist=0123456789'],
                                 input=raw.getvalue(),capture_output=True,check=True)
            text=proc.stdout.decode().strip()
            output=out/f'counter_{t:04}.png'
            img.save(output)
            writer.writerow(dict(game_s=t,video_s=round(when,3),reading=text if re.fullmatch('[0-9]{1,5}',text) else '',image=output.name))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('episode',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args();sample(a.episode,a.out)
