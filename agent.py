"""CPU pixel policy. Only the brief, observation pixels, timing and input feedback reach decisions."""
import io
import re
import shutil
import subprocess
import time
from collections import Counter, deque
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage
from gga.protocol import Action


@dataclass(frozen=True)
class Brief:
    mode: str
    opener: str
    restart: str
    directions: tuple
    tap: str = ""
    pointer: bool = False
    explicit_restart: bool = False
    build_key: str = ""
    restart_key: str = ""      # generic: key that restarts after a game over
    move_keys: tuple = ()      # generic: movement keys the brief actually names


def parse_brief(info):
    description = str(info.get("description") or "").lower()
    controls = str(info.get("controls") or "").lower()
    text = description + " " + controls
    if re.search(r"\bline\b", text) and re.search(r"\b(stay|follow|track|staying|following)\b", text):
        mode = "track"
    elif re.search(r"\b(aim|shoot|shooting|fire continuously)\b", text):
        mode = "aim"
    elif re.search(r"\b(grid|dungeon|stairs)\b", text):
        mode = "grid"
    elif re.search(r"\b(build|dig|factory|factories)\b", text):
        mode = "construct"
    else:
        mode = "explore"

    directions = ()
    if re.search(r"\barrow(?:s|\s+keys?)?\b",controls):
        directions = ("ArrowLeft","ArrowRight","ArrowUp","ArrowDown")
    elif re.search(r"\bw[\s,/+–-]*a[\s,/+–-]*s[\s,/+–-]*d\b",controls):
        directions = ("a","d","w","s")

    def key_for(verbs):
        # Require an entire key token. An ordinary word ending in 's' is not a binding.
        pattern = (r"\b(?:press\s+|tap\s+|use\s+)?(?:the\s+)?[('\"\[]?"
                   r"\b(space\s?bar|space|enter|return|any key|[a-z0-9])\b"
                   r"[)'\"]?\]?(?:\s+key)?\s*(?:to\s+|[:=–-]\s*)"
                   + r"(?:" + verbs + r")\b")
        match = re.search(pattern,controls)
        if not match:
            # Action-first clauses such as "Jump: X" or "restart with Enter".
            # Require a separator or an input verb before a complete key token.
            token = r"(space\s?bar|space|enter|return|any key|[a-z0-9])"
            reversed_binding = (r"(?:^|[.;,!\n]\s*|\band\s+)(?:to\s+)?(?:" + verbs
                                + r")\s*(?:[:=–-]\s*|\bwith\s+|,\s*(?:press|tap)\s+)"
                                + r"(?:the\s+)?[(\[\x22']?" + token
                                + r"\b[)\]\x22']?(?:\s+key)?(?=\s*(?:$|[.;,!?]|\band\b))")
            match = re.search(reversed_binding, controls)
        if not match:
            return ""
        key = match[1]
        return {"space bar":"Space","spacebar":"Space","space":"Space","any key":"Space",
                "enter":"Enter","return":"Enter"}.get(key,key)

    opener = key_for("start|begin|play")
    if not opener and re.search(r"\bclick\s+(?:the\s+)?(?:play|start|begin)\b",controls):
        opener = "click"
    raw = str(info.get("controls") or "")
    # --- generic additions (never change what the four specialist skills read above) ---
    key_name = lambda k: {"space bar":"Space","spacebar":"Space","space":"Space","any key":"Space",
                          "enter":"Enter","return":"Enter"}.get(k,k)
    start_verbs = "start|begin|play|launch|serve|go|continue|release|ready|shoot|fire"
    generic_open = opener or key_for(start_verbs)
    if not generic_open and re.search(r"\bpress\s+any\s+key\b",controls):
        generic_open = "Space"
    def sentence_key_for(verbs):
        m = re.search(r"\b(?:(?:press|tap|use)\s+(?:the\s+)?([a-z0-9])|(space\s?bar|space|enter|return))\b(?:\s+key)?\s+to\s+"
                      r"[^.;!?]*?\b(?:" + verbs + r")\b", controls)
        return key_name(m[1] or m[2]) if m else ""
    restart_key = (key_for("restart|retry|play again|try again|start again|new game|start or restart")
                   or sentence_key_for("restart|retry|play again|try again"))
    if not restart_key and generic_open and generic_open != "click" and re.search(
            r"\b(?:and|then)\s+again\b|\bagain\s+after\b|\btry again\b|\bplay again\b|\brestart\b|\bretry\b",controls):
        restart_key = generic_open
    arrow_word = bool(re.search(r"\barrow(?:s|\s+keys?)?\b",controls))
    horiz = re.search(r"\bleft\s*(?:and|or|/|,)\s*right\b|\bright\s*(?:and|or|/|,)\s*left\b",controls)
    vert = re.search(r"\bup\s*(?:and|or|/|,)\s*down\b|\bdown\s*(?:and|or|/|,)\s*up\b",controls)
    def arrow_set():
        full = (not (horiz or vert)) or (horiz and vert)
        return (("ArrowLeft","ArrowRight","ArrowUp","ArrowDown") if full else
                ("ArrowLeft","ArrowRight") if horiz else ("ArrowUp","ArrowDown"))
    letters = ()
    if re.search(r"\bWASD\b",raw,re.I) and not re.search(r"\bwasd\b[a-z]",controls):
        letters = ("a","d","w","s")
    else:
        found = set()
        for m in re.finditer(r"(?<![A-Za-z])([WASD])(?:\s*(?:,|/|\+|&|and|or)\s*([WASD]))+(?![A-Za-z])",raw):
            found |= set(re.findall(r"(?<![A-Za-z])([WASD])(?![A-Za-z])",m.group(0)))
        letters = tuple(k for k in ("a","d","w","s") if k.upper() in found)
    # An explicit "arrow keys" wins; named letters come next; a bare "left and right" phrase last.
    move_keys = arrow_set() if arrow_word else letters or (arrow_set() if (horiz or vert) else ())
    build_key = key_for("build|construct|place")
    # An explicit list can offer multiple buildings. Use the first declared choice.
    listed = re.search(r"\bpress\s+([a-z0-9])\s*(?:,\s*[a-z0-9]\s*)*"
                       r",?\s*(?:or|and)\s+[a-z0-9]\s+to\s+(?:build|construct|place)\b", controls)
    if listed:
        build_key = listed[1]
    # Specialist skills keep reading exactly what they always read; only the generic
    # fallback ("explore") uses the wider opener/restart/movement parsing.
    generic = mode == "explore"
    open_key = generic_open if generic else opener
    tap = key_for("jump|interact|rotate|select|fire")
    if generic and not tap:
        tap = key_for("jump|flap|hop|thrust|boost|shoot") or sentence_key_for("jump|flap|hop|thrust|boost|shoot|fire")
    return Brief(mode, open_key, key_for("restart|retry|play again") or (restart_key if generic else "") or open_key,
                 directions, tap,
                 bool(re.search(r"\b(click|mouse|pointer|drag)\b",controls)),
                 bool(key_for("restart|retry|play again")), build_key,
                 restart_key if generic else "", move_keys if generic else ())


def blobs(mask, minimum=3):
    labels, _ = ndimage.label(mask)
    boxes = ndimage.find_objects(labels)
    return [(a.start,b.start,a.stop,b.stop) for a,b in boxes if
            (a.stop-a.start)*(b.stop-b.start)>=minimum]


def point(box):
    y,x,yy,xx=box
    return (x+xx-1)//2,(y+yy-1)//2


def motion(key, frames=2):
    return Action("sequence", {"steps":[{"keys":[key],"duration_frames":frames},{"duration_frames":0}]})


def text_targets(image, names):
    """Optional local OCR for infrequent UI decisions. Return native coordinates."""
    if not shutil.which("tesseract"):
        return []
    view=image.copy()
    view.thumbnail((1000,700))
    stream=io.BytesIO()
    view.save(stream,format="PNG")
    try:
        proc=subprocess.run(["tesseract","stdin","stdout","--psm","11","tsv"],input=stream.getvalue(),
                            stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=2,check=False)
    except (OSError,subprocess.TimeoutExpired):
        return []
    result=[]
    for line in proc.stdout.decode(errors="replace").splitlines()[1:]:
        fields=line.split("\t")
        if len(fields)!=12:
            continue
        term=re.sub("[^a-z]","",fields[-1].lower())
        if term in names:
            x,y,w,h=map(int,fields[6:10])
            result.append((term,round((x+w/2)*image.width/view.width),round((y+h/2)*image.height/view.height)))
    return result


class Agent:
    def __init__(self):
        self.last=float("inf")
        self.config=None
        self.previous=None

    def reset_attempt(self):
        self.prev_band=None
        self.static=0
        self.last_nudge=-99
        self.last_open=0
        self.opened=False
        self.open_frame=-100
        self.next_scan=0
        self.previous=None
        self.attempt_steps=0
        self.visits=Counter()
        self.old_target=None
        self.track_x=None
        self.next_motor_frame=0
        self.track_y=None
        self.pending_dx=0
        self.grid_action_frame=-100
        self.grid_pending = None
        self.grid_pitch = None
        self.grid_blocked = set()
        self.missing_player=0
        self.stalled_directions = set()

    def step(self, obs, tools):
        before=time.perf_counter()
        if (self.config is None or obs.elapsed_s<self.last or
            (obs.elapsed_s==self.last and not obs.last_action)):
            self.config=parse_brief(obs.info)
            self.reset_attempt()
        report=obs.last_action or {}
        if any(d.get("code") in ("reload","relaunch") for d in report.get("dropped",[])):
            self.reset_attempt()
        self.last=obs.elapsed_s
        self.frame=obs.frame or 0
        self.attempt_steps+=1
        image=Image.open(io.BytesIO(obs.image))
        w,h=image.size
        size=(max(1,w//4),max(1,h//4))
        if self.config.mode == "grid":
            size = (400, max(1, round(400*h/w)))
        image.draft("RGB",size)
        small=image.convert("RGB").resize(size,Image.Resampling.BILINEAR)
        arr=np.asarray(small).astype(np.int16)
        self.scale=(w/arr.shape[1],h/arr.shape[0])
        self.note={}
        if report.get("ok") is False or any(d.get("code") in ("input_failed","release_failed") for d in report.get("dropped",[])):
            action=Action("wait",{"duration_ms":50,"release_inputs":True})
            self.old_target=None
            self.grid_pending=None
            self.pending_dx=0
            self.stalled_directions.clear()
        else:
            action=self.decide(obs.image,arr)
        self.previous=arr
        action.meta={"skill":self.config.mode,"frame":self.frame,"decision_ms":round((time.perf_counter()-before)*1000,2),**self.note}
        return action

    def decide(self,image,arr):
        mode=self.config.mode
        if not self.opened and self.config.opener and self.config.opener!="click":
            self.opened=True
            self.open_frame=self.frame
            self.note["intent"]="open"
            return Action("press_key",{"key":self.config.opener})
        if mode=="track":
            return self.line(arr)
        r,g,b=arr.transpose(2,0,1)
        H,W=r.shape
        menu_possible = mode == "aim" or (mode == "construct" and np.mean(arr.max(axis=2)<14)>.5)
        if menu_possible and self.frame-self.open_frame>16:
            panels=blobs((r>14)&(r<75)&(g>r)&(b>=g)&(b<100),120)
            buttons=[q for q in panels if W*.12<q[3]-q[1]<W*.64 and
                     H*.025<q[2]-q[0]<H*.16 and 2.1<(q[3]-q[1])/(q[2]-q[0])<12 and
                     abs(point(q)[0]-W/2)<W*.05]
            if buttons:
                target=min(buttons,key=lambda q:q[0])
                self.opened=True
                self.open_frame=self.frame
                self.note["intent"]="select menu button"
                return Action("click",self.native(*point(target),arr))
        if self.frame>=self.next_scan and (not self.opened or mode=="grid" and self.attempt_steps>10 and self.old_target is None):
            self.next_scan=self.frame+(100 if self.opened else 20)
            hits=text_targets(Image.open(io.BytesIO(image)),{"play","start","restart","ok","begin","mission"})
            if hits and self.frame-self.open_frame>12:
                word,x,y=hits[0]
                self.open_frame=self.frame
                self.opened=True
                self.note["ui"]=word
                if word in ("mission","restart") and self.config.restart not in ("","click"):
                    return Action("press_key",{"key":self.config.restart})
                return Action("click",{"x":x,"y":y})
        if not self.opened and self.config.opener=="click" and self.frame-self.open_frame>20:
            self.open_frame=self.frame
            self.note["intent"]="probe visible button"
            return self.menu_probe(arr)
        if mode=="aim": return self.aim(arr)
        if mode=="grid": return self.grid(arr)
        if mode=="construct": return self.construct(arr)
        return self.explore(arr,r,g,b)

    def explore(self,arr,r,g,b):
        """Generic fallback for games none of the specialist skills fit.

        It only uses what the brief says (keys, pointer) and one signal from the screen:
        whether anything changed. A frozen screen means a menu or a game over, so it presses the
        restart or start key. Everything else is blind but covers the declared controls."""
        cfg=self.config
        H,W=r.shape
        n=self.attempt_steps
        band=arr[int(H*.08):]
        diff=9.0
        if self.prev_band is not None and self.prev_band.shape==band.shape:
            diff=float(np.abs(band-self.prev_band).mean())
        self.prev_band=band
        self.static=self.static+1 if diff<.3 else 0
        key=cfg.restart_key or (cfg.opener if cfg.opener not in ("","click") else "")
        if self.static>=8 and n-self.last_nudge>=10:
            self.last_nudge=n
            self.static=0
            if key:
                self.note["intent"]="frozen screen: restart"
                return Action("press_key",{"key":key})
            if cfg.pointer:
                self.note["intent"]="frozen screen: probe button"
                return self.menu_probe(arr)
        if cfg.opener not in ("","click") and n-self.last_open>=25:
            self.last_open=n
            self.note["intent"]="start key again"
            return Action("press_key",{"key":cfg.opener})
        if cfg.tap and n%4==1:
            return Action("press_key",{"key":cfg.tap})
        keys=cfg.move_keys or cfg.directions
        if keys:
            return motion(keys[(n//6)%len(keys)],3)
        if cfg.pointer and n%3==1:
            contrast=arr.max(2)-arr.min(2)
            targets=[q for q in blobs(contrast>60,10) if 2<q[3]-q[1]<W*.25 and 2<q[2]-q[0]<H*.25]
            if targets:
                target=min(targets,key=lambda q:self.visits[point(q)])
                self.visits[point(target)]+=1
                return Action("click",self.native(*point(target),arr))
        return Action("skip")

    def native(self,x,y,arr):
        return {"x":int(np.clip(round((x+.5)*self.scale[0]),0,round(arr.shape[1]*self.scale[0])-1)),
                "y":int(np.clip(round((y+.5)*self.scale[1]),0,round(arr.shape[0]*self.scale[1])-1))}

    def menu_probe(self,arr):
        light=arr.min(axis=2)>150
        groups=blobs(ndimage.binary_dilation(light,structure=np.ones((2,4))),10)
        H,W=light.shape
        candidates=[b for b in groups if .15*W<point(b)[0]<.85*W and .18*H<point(b)[1]<.86*H and 1.1<(b[3]-b[1])/(b[2]-b[0])<9]
        if not candidates: return Action("skip")
        target=min(candidates,key=lambda b:abs(point(b)[0]-W/2)+abs(point(b)[1]-H*.52))
        self.opened=True
        return Action("click",self.native(*point(target),arr))

    def line(self,arr):
        r,g,b=arr.transpose(2,0,1)
        green=(g>r+16)&(g>b+35)
        purple=(b>r+19)&(b>g+25)&(r>50)
        mask=green|purple
        col=mask.sum(0)
        H,W=mask.shape
        if col.max()<H*.25:
            if self.frame-self.open_frame>=18 and self.config.restart:
                self.open_frame=self.frame
                self.track_x=self.track_y=None
                self.pending_dx=0
                self.note["intent"]="reopen"
                if self.config.restart == "click":
                    return self.menu_probe(arr)
                return Action("press_key",{"key":self.config.restart})
            return Action("skip")
        center=int(np.argmax(col))
        blue=(b>r+55)&(b>g+20)
        dark=arr.max(2)<75
        body=ndimage.binary_opening(blue|dark|purple,structure=np.ones((2,3)))
        options=[q for q in blobs(body,8) if 4<=q[3]-q[1]<=W*.11
                 and .55<(q[3]-q[1])/(q[2]-q[0])<1.8 and H*.48<point(q)[1]<H*.93]
        if not options: return Action("skip")
        obj=max(options,key=lambda q:(q[3]-q[1])*(q[2]-q[0])
                -.5*abs(point(q)[1]-(self.track_y or H*.80)))
        x,y=point(obj)
        self.track_x,self.track_y=x,y
        half=max(2,(obj[3]-obj[1])/2)
        danger=blobs((r>190)&(g>60)&(g<200)&(b<95),3)
        # Model predictive control. We see the frame before the previous command acts.
        # Estimate that command's displacement before optimizing the next one.
        stride=max(1,round(half*.75))
        start=int(np.clip(x+self.pending_dx*stride,0,W-1))
        positions=np.arange(W)
        moves=np.arange(-4,5)
        ticks=np.arange(1,5)
        displacement=np.sign(moves[:,None])*np.minimum(abs(moves[:,None]),ticks)*stride
        path=np.clip(positions[:,None,None]+displacement[None,:,:],0,W-1)
        end=path[:,:,-1]
        future=np.zeros(W)
        rate=3.1
        on_line=np.abs(positions-center)<=half
        for block in reversed(range(6)):
            utility=0
            for i in range(4):
                t=5+4*block+i
                bad=np.zeros(W,dtype=bool)
                for top,left,bottom,right in danger:
                    if top+rate*t-half<y<bottom+rate*t+half:
                        bad|=(positions>left-half-1)&(positions<right+half+1)
                reward=on_line*.38-bad*1.8-.003*np.abs(positions-center)
                utility=utility+reward[path[:,:,i]]
            values=utility+.94*future[end]-.015*abs(moves)
            future=values.max(axis=1)
        choice=int(moves[np.argmax(values[start])])
        self.pending_dx=choice
        self.note.update(player_x=x,line_x=center,projected_x=start,move_frames=choice)
        if not choice or not self.config.directions: return Action("skip")
        return motion(self.config.directions[int(choice>0)],abs(choice))

    def aim(self,arr):
        r,g,b=arr.transpose(2,0,1)
        H,W=r.shape
        # Detect compact bright objects; prefer colored targets displaced from the player.
        colored=(r>1.48*g)&(r>1.4*b)&(r>95)&(abs(g-b)<35)
        own=(g>r+8)&(g>b+30)&(g>95)
        player_blobs=[q for q in blobs(ndimage.binary_dilation(own),8)
                      if H*.08<point(q)[1]<H*.91 and q[2]-q[0]>=3 and q[3]-q[1]>=3]
        player=point(max(player_blobs,key=lambda q:(q[2]-q[0])*(q[3]-q[1]))) if player_blobs else (W/2,H/2)
        opts=[q for q in blobs(ndimage.binary_closing(colored),3)
              if H*.08<point(q)[1]<H*.94 and 1<q[3]-q[1]<W*.15 and q[2]-q[0]<H*.16]
        if not opts and self.previous is not None:
            diff=np.abs(arr-self.previous).max(2)
            opts=[q for q in blobs(ndimage.binary_closing(diff>50),6)
                  if H*.12<point(q)[1]<H*.9 and 2<q[3]-q[1]<W*.12]
        far=[point(q) for q in opts if abs(point(q)[0]-player[0])+abs(point(q)[1]-player[1])>H*.025]
        if far:
            x,y=min(far,key=lambda p:(p[0]-player[0])**2+(p[1]-player[1])**2)
            self.old_target=(x,y)
        else:
            x,y=self.old_target or (W*.65,H*.5)
        dirs=self.config.directions
        key=[dirs[(1,3,0,2)[(self.frame//36)%4]]] if dirs else []
        self.note.update(intent="aim and fire",target=[int(x),int(y)],candidates=len(far))
        return Action("sequence",{"steps":[{**self.native(x,y,arr),"keys":key,"buttons":["left"],"duration_frames":4},{"duration_frames":0}]})

    @staticmethod
    def has_margin_message(arr):
        height, width = arr.shape[:2]
        neutral = (arr.min(2) > 50) & (arr.max(2) - arr.min(2) < 32)
        margin = neutral[:, :max(1, round(width * .072))]
        body = neutral[:, :max(1, round(width * .5))]
        rows = (margin.sum(1) >= 2) & (body.sum(1) >= max(6, width * .0175))
        return bool(rows[round(height*.1):round(height*.95)].any())

    def grid(self,arr):
        r,g,b=arr.transpose(2,0,1)
        H,W=r.shape
        if self.frame-self.grid_action_frame<9: return Action("skip")
        # The map's upper blue quantiles estimate wall brightness independently of a single tile.
        board_blue = b[max(0,H//20)::2, ::2]
        bright_level = max(65, float(np.percentile(board_blue, 98)))
        bright_scale = np.clip(bright_level/180, .55, 1.45)
        yellow=(r>100*bright_scale)&(g>92*bright_scale)&(b<g*.82)&(r<g*1.4)
        markers=[q for q in blobs(ndimage.binary_dilation(yellow),7)
                 if q[0]>H*.035 and .70<(q[3]-q[1])/(q[2]-q[0])<1.45 and q[2]-q[0]<H*.15]
        if not markers or not self.config.directions:
            self.old_target=None
            self.missing_player+=1
            if self.missing_player>=3 and self.config.restart not in ("","click") and self.frame-self.open_frame>=25:
                self.open_frame=self.frame
                self.missing_player=0
                self.note["intent"]="probe restart after missing avatar"
                return Action("press_key",{"key":self.config.restart})
            return Action("skip")
        self.missing_player=0
        box=max(markers,key=lambda q:(q[2]-q[0])*(q[3]-q[1]))
        px,py=point(box)
        pitch = self.grid_pitch or max(4, ((box[3]-box[1]) + (box[2]-box[0])) / 2 - .5)
        steps = [(-1,0), (1,0), (0,-1), (0,1)]
        cell = (round(px/3), round(py/3))
        if self.grid_pending:
            old_x, old_y, old_cell, direction = self.grid_pending
            dx, dy = steps[direction]
            distance = (px-old_x)*dx + (py-old_y)*dy
            if distance < pitch*.35 and abs(px-old_x)+abs(py-old_y) < pitch*.4:
                self.grid_blocked.add((old_cell, direction))
                self.stalled_directions.add(direction)
                if (len(self.stalled_directions) >= 3 and self.config.explicit_restart
                        and self.has_margin_message(arr)):
                    # A still avatar by itself is normal when a wall blocks a move.
                    count = len(self.stalled_directions)
                    self.reset_attempt()
                    self.opened = True
                    self.open_frame = self.frame
                    self.note.update(intent="restart after stalled moves and message", stalled_directions=count)
                    return Action("press_key", {"key": self.config.restart})
            elif .65*pitch < distance < 1.4*pitch:
                self.stalled_directions.clear()
                self.grid_pitch = pitch = .75*pitch + .25*distance
            else:
                self.stalled_directions.clear()
                self.grid_blocked.clear()
                self.visits.clear()
            self.note["observed_motion"] = int(distance)
            self.grid_pending = None
        self.old_target = (px,py)
        self.visits[cell] += 1
        queue = deque([(0,0,None,0)])
        seen = {(0,0)}
        options = []
        radius = max(2, round(pitch*.38))
        while queue:
            i,j,first,depth = queue.popleft()
            cx,cy = round(px+i*pitch), round(py+j*pitch)
            for k,(dx,dy) in enumerate(steps):
                v = (i+dx,j+dy)
                if v in seen or (depth == 0 and (cell,k) in self.grid_blocked):
                    continue
                nx,ny = round(px+v[0]*pitch), round(py+v[1]*pitch)
                if nx-radius<0 or nx+radius>=W or ny-radius<H*.04 or ny+radius>=H:
                    continue
                seen.add(v)
                patch = arr[ny-radius:ny+radius+1,nx-radius:nx+radius+1]
                pr,pg,pb = patch.transpose(2,0,1)
                # Stairs have pale blue highlights; the surrounding walls have darker blue texture.
                stairs = np.count_nonzero((pb>190*bright_scale)&(pg>135*bright_scale)&(pr>95*bright_scale)) >= 3
                warm = (pr>95*bright_scale) & (pr>pg*1.35) & (pr>pb*1.15)
                resource = np.count_nonzero(warm) >= 3
                flower = np.count_nonzero(warm & (pb>pg*.93) & (pb>pr*.45)) >= 3
                if not (stairs or resource) and (pb.mean()>88*bright_scale or pb.max()<25*bright_scale):
                    continue
                move = k if first is None else first
                novelty = self.visits[(round(nx/3),round(ny/3))]
                # Nutrients multiply the reward of each later floor. Prefer a small detour
                # for a visible flower while sufficiently close to collect it.
                gain = (90 if flower and depth<5 else 72 if stairs else 38 if resource else 0) - (depth+1) - 4*min(8,novelty)
                target = "stairs" if stairs else "resource" if resource else "explore"
                options.append((gain,move,target))
                if depth<30:
                    queue.append((*v,move,depth+1))
        if not options:
            self.grid_blocked.clear()
            return Action("skip")
        _,k,target = max(options,key=lambda item:item[0])
        self.grid_pending = (px,py,cell,k)
        self.grid_action_frame = self.frame
        self.note.update(intent=target,player=[px,py],pitch=round(pitch,2))
        return Action("press_key",{"key":self.config.directions[k],"hold_ms":50})

    def construct(self,arr):
        H,W,_=arr.shape
        r,g,b=arr.transpose(2,0,1)
        # Prefer distinct compact mineral patches touching excavated dark ground.
        stone=(b>55)&(b>r*1.06)&(g>48)&(r>42)&(r<185)&(g<180)
        patches=blobs(ndimage.binary_opening(stone),12)
        candidates=[q for q in patches if H*.15<point(q)[1]<H*.87 and W*.15<point(q)[0]<W*.85
                    and 3<q[3]-q[1]<W*.11 and 3<q[2]-q[0]<H*.13]
        if not candidates: return Action("skip")
        if self.attempt_steps%4==0 and self.old_target is not None:
            target=self.old_target
        else:
            def priority(q):
                x,y=point(q)
                return (self.visits[(x//4,y//4)],abs(x-W*.48)+abs(y-H*.50))
            box=min(candidates,key=priority)
            x,y=point(box)
            self.visits[(x//4,y//4)]+=1
            target=self.native(x,y,arr)
            self.old_target=target
        self.note.update(intent="dig adjacent block",target=list(target.values()))
        if self.attempt_steps%4==0 and self.config.build_key:
            self.note["intent"]="hover and build"
            return Action("sequence",{"steps":[{**target,"duration_frames":1},
                                               {**target,"keys":[self.config.build_key],"duration_frames":1},{"duration_frames":0}]})
        return Action("click",target)
