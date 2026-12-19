"""Save the game displays surrounding restart actions using the harness wall-time/video offset."""
import argparse
import io
import json
from pathlib import Path
import subprocess
from PIL import Image,ImageDraw

def collect(episode,out):
    meta=json.loads((episode/'episode.json').read_text())
    if meta['game']!='off_line':raise ValueError('Expected Off Line')
    rows=map(json.loads,(episode/'steps.jsonl').read_text().splitlines())
    video=next((episode/'video').glob('*.webm'))
    out.mkdir(parents=True,exist_ok=True)
    index=[]
    for r in rows:
        if r.get('meta',{}).get('intent')!='reopen':continue
        t=r['action_sent_wall_s']-meta['video_start_s']
        for offset in (-.28,-.12,.04):
            time=max(0,t+offset)
            cmd=['ffmpeg','-v','error','-ss',str(time),'-i',str(video),'-frames:v','1','-threads','1',
                 '-c:v','png','-f','image2pipe','-']
            data=subprocess.run(cmd,capture_output=True,check=True).stdout
            if not data:continue
            im=Image.open(io.BytesIO(data)).convert('RGB')
            area=im.crop((im.width//5,im.height//4,im.width*4//5,im.height*58//100))
            name=f"step_{r['step']:04}_{round(offset*1000):+04}.png"
            area.save(out/name)
            index.append(dict(game_s=r['elapsed_s'],video_s=round(time,3),file=name))
    (out/'index.json').write_text(json.dumps(index,indent=2))
    return index

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('episode',type=Path)
    p.add_argument('out',type=Path)
    a=p.parse_args(); collect(a.episode,a.out)
