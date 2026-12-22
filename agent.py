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
    hold_fire: bool = False    # generic: the tap key fires, so keep it down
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
    if not restart_key:
        m = re.search(r"\bpress\s+(?:the\s+)?(space\s?bar|space|enter|return|[a-z0-9])\b[^.;!?]{0,80}?"
                      r"\b(?:restart|retry|try again|play again|start again)\b", controls)
        if m:
            restart_key = key_name(m[1])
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
    hold_fire = bool(generic and tap and tap in (key_for("fire|shoot|attack|blast"),
                                                  sentence_key_for("fire|shoot|attack|blast")))
    return Brief(mode, open_key, key_for("restart|retry|play again") or (restart_key if generic else "") or open_key,
                 directions, tap,
                 bool(re.search(r"\b(click|mouse|pointer|drag)\b",controls)),
                 bool(key_for("restart|retry|play again")), build_key,
                 restart_key if generic else "", hold_fire, move_keys if generic else ())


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


# ---------------------------------------------------------------------------
# Generic perception for unseen games (step 3b).
# Nothing here knows any game. It tracks coloured blobs between frames and works out, from
# what moves when a key is pressed, which blob is the player and what each key does.
# ---------------------------------------------------------------------------
def find_objects(arr, top=.08, min_area=6, big_frac=.03):
    """Foreground blobs against the most common colour. Touching objects of different colours are
    separated, so a player standing on the ground or against a wall is still its own blob.
    Returns (blobs, foreground mask), or None for cluttered scenes."""
    H,W,_=arr.shape
    y0=int(H*top)
    sub=arr[y0:]
    code=(sub>>5)&7
    key=code[...,0]*64+code[...,1]*8+code[...,2]
    vals,counts=np.unique(key,return_counts=True)
    bg=sub[key==vals[counts.argmax()]].mean(axis=0)
    fgmask=np.abs(sub-bg).max(axis=2)>48
    labels,n=ndimage.label(fgmask)
    if n>160:
        return None
    out=[]

    def emit(mask,sl):
        ys,xs=np.nonzero(mask)
        if len(ys)<min_area:
            return
        h=ys.max()-ys.min()+1
        w=xs.max()-xs.min()+1
        out.append({"cx":sl[1].start+xs.mean(),"cy":sl[0].start+ys.mean()+y0,"w":int(w),"h":int(h),
                    "area":int(len(ys)),"color":sub[sl][mask].mean(axis=0),"big":len(ys)>big_frac*H*W})

    for i,sl in enumerate(ndimage.find_objects(labels),1):
        m=labels[sl]==i
        area=int(m.sum())
        if area<min_area:
            continue
        cc=key[sl][m]
        cv,cn=np.unique(cc,return_counts=True)
        if len(cv)==1:
            emit(m,sl)
            continue
        pix=sub[sl][m]
        # merge colour codes whose real colours are close (JPEG noise straddles code boundaries)
        clusters=[]
        for o in np.argsort(-cn):
            mean=pix[cc==cv[o]].mean(axis=0)
            for c in clusters:
                if np.abs(c["mean"]-mean).max()<60:
                    c["codes"].append(cv[o]); c["n"]+=int(cn[o])
                    break
            else:
                clusters.append({"mean":mean,"codes":[cv[o]],"n":int(cn[o])})
        if len(clusters)==1:
            emit(m,sl)
            continue
        for c in clusters:
            if c["n"]<min_area:
                continue
            cmask=m&np.isin(key[sl],c["codes"])
            if ndimage.binary_erosion(cmask).sum()<3:
                continue                    # a one-pixel edge ring, not an object
            part,pn=ndimage.label(cmask)
            for j in range(1,pn+1):
                emit(part==j,sl)
    full=np.zeros((H,W),dtype=bool)
    full[y0:]=fgmask
    return out,full,bg


def ckey(color):
    return tuple(int(c)//48 for c in color)


class Track:
    _next=0
    def __init__(self,o):
        Track._next+=1
        self.id=Track._next
        self.update_from(o)
        self.vx=self.vy=0.0
        self.dx=self.dy=0.0
        self.missed=0
        self.age=0
        self.resp={}            # key -> [sum dx, sum dy, n, sum of squares] while that key was the only move key held
        self.path=deque(maxlen=12)
        self.samples={}         # key -> recent (dx, dy)

    def update_from(self,o):
        self.cx,self.cy,self.w,self.h,self.area=o["cx"],o["cy"],o["w"],o["h"],o["area"]
        self.color=o["color"]
        self.big=o["big"]
        self.ck=ckey(self.color)

    def speed(self):
        return float(np.hypot(self.vx,self.vy))


class Tracker:
    """Persistent identities for blobs. Greedy nearest match on predicted position, colour and size."""
    def __init__(self):
        self.tracks={}

    def update(self,objs,key):
        cands=[]
        for t in self.tracks.values():
            px,py=t.cx+t.vx,t.cy+t.vy
            for j,o in enumerate(objs):
                d=float(np.hypot(o["cx"]-px,o["cy"]-py))
                dc=float(np.abs(o["color"]-t.color).max())
                ratio=o["area"]/max(1,t.area)
                if d<36+1.2*t.speed() and dc<60 and .4<ratio<2.5:
                    cands.append((d+dc*.05,t.id,j))
        cands.sort()
        used_t,used_o,vanished=set(),set(),[]
        for _,tid,j in cands:
            if tid in used_t or j in used_o:
                continue
            used_t.add(tid); used_o.add(j)
            t=self.tracks[tid]
            o=objs[j]
            t.dx,t.dy=o["cx"]-t.cx,o["cy"]-t.cy
            t.vx,t.vy=t.dx,t.dy
            t.update_from(o)
            t.missed=0
            t.age+=1
            t.path.append((t.cx,t.cy))
            r=t.resp.setdefault(key,[0.0,0.0,0,0.0])
            r[0]+=t.dx; r[1]+=t.dy; r[2]+=1; r[3]+=t.dx*t.dx+t.dy*t.dy
            t.samples.setdefault(key,deque(maxlen=16)).append((t.dx,t.dy))
        # second pass: a blob that jumped further than the normal radius (stepwise movement)
        far=[]
        for tid,t in self.tracks.items():
            if tid in used_t:
                continue
            for j,o in enumerate(objs):
                if j in used_o:
                    continue
                dc=float(np.abs(o["color"]-t.color).max())
                ratio=o["area"]/max(1,t.area)
                d=float(np.hypot(o["cx"]-t.cx,o["cy"]-t.cy))
                if d<140 and dc<35 and .7<ratio<1.4:
                    far.append((d+dc,tid,j))
        far.sort()
        for _,tid,j in far:
            if tid in used_t or j in used_o:
                continue
            used_t.add(tid); used_o.add(j)
            t=self.tracks[tid]
            o=objs[j]
            t.dx,t.dy=o["cx"]-t.cx,o["cy"]-t.cy
            t.vx=t.vy=0.0                      # a jump says nothing about speed
            t.update_from(o)
            t.missed=0
            t.age+=1
            t.path.append((t.cx,t.cy))
            r=t.resp.setdefault(key,[0.0,0.0,0,0.0])
            r[0]+=t.dx; r[1]+=t.dy; r[2]+=1; r[3]+=t.dx*t.dx+t.dy*t.dy
            t.samples.setdefault(key,deque(maxlen=16)).append((t.dx,t.dy))
        for tid in list(self.tracks):
            if tid not in used_t:
                t=self.tracks[tid]
                t.missed+=1
                if t.missed==1:
                    vanished.append(t)
                if t.missed>=3:
                    del self.tracks[tid]
        for j,o in enumerate(objs):
            if j not in used_o:
                t=Track(o)
                t.path.append((t.cx,t.cy))
                self.tracks[t.id]=t
        return vanished

    def live(self):
        return [t for t in self.tracks.values() if t.missed==0]


def response_vectors(track,keys):
    """Mean displacement per key, minus the mean over keys, so constant drift cancels out.
    Also returns a consistency-weighted strength: a real avatar repeats the same move for the same key."""
    vec,spread={},[]
    for k in keys:
        r=track.resp.get(k)
        if r is None or r[2]<2:
            continue
        mx,my=r[0]/r[2],r[1]/r[2]
        vec[k]=(mx,my)
        spread.append(max(0.0,r[3]/r[2]-mx*mx-my*my)**.5)
    if len(vec)<2:
        return {},0.0
    mx=np.mean([v[0] for v in vec.values()]); my=np.mean([v[1] for v in vec.values()])
    rel={k:(v[0]-mx,v[1]-my) for k,v in vec.items()}
    raw=max(float(np.hypot(*v)) for v in rel.values())
    penalty=.25 if None in vec else 1.0        # a jumper's motion varies by nature; compare it with 'no key'
    return rel,raw/(1.0+penalty*float(np.mean(spread)))


def pick_avatar(tracker,keys):
    """The player is the blob whose motion differs most between keys (rocks and bullets don't care)."""
    scored=[]
    for t in tracker.live():
        if t.big or t.age<3:
            continue
        rel,s=response_vectors(t,keys)
        if rel:
            scored.append((s,t.id,rel))
    scored.sort(reverse=True)
    if not scored or scored[0][0]<1.2:
        return None,{}
    if len(scored)>1 and scored[0][0]<1.4*scored[1][0]:
        return None,{}
    return scored[0][1],scored[0][2]


class Pilot:
    """Generic controller built on the tracker. Learns online, per game, from three signals only:
    which blob responds to keys, which blobs vanish when touched, and how long each policy survives."""

    def __init__(self,keys,tap):
        self.keys=[k for k in keys] or ([tap] if tap else [])
        self.tap=tap
        self.tap_only=bool(tap) and self.keys==[tap]
        self.rkeys=self.keys if len(self.keys)>=2 else self.keys+[None]
        self.visits=Counter()
        self.fg=None
        self.tracker=Tracker()
        self.avatar_id=None
        self.snap=None
        self.ctl={}
        self.good=Counter()
        self.deadly=Counter()
        self.tried=Counter()
        self.arm="avoid"
        self.arm_stats={"avoid":[],"intercept":[]}
        self.arm_value={"avoid":[],"intercept":[]}   # per block: (consumed - 4 * game overs) per minute
        self.consumed=0
        self.gameovers=0
        self.block_n=0
        self.block_start=(0,0,0)
        self.blocks=0
        self.attempts=0
        self.attempt_start=0
        self.n=0
        self.last_key=None
        self.recent=deque(maxlen=12)
        self.shape=(250,400)
        self.lead=3.0
        self.base_y=None
        self.air_start=None
        self.ok=False
        self.locked=False
        self.in_over=False
        self.lost_since=None
        self.lead_learned=False
        self.missing=0
        self.walk=[]            # colours the avatar has been seen to stand on
        self.bg=None
        self.arr=None

    # ---- lifecycle
    def new_attempt(self,frame):
        self.tracker=Tracker()
        self.avatar_id=None
        self.last_key=None
        self.recent.clear()
        self.attempt_start=frame
        self.air_start=None

    def game_over(self,frame):
        self.arm_stats[self.arm].append(max(1,frame-self.attempt_start))
        self.attempts+=1
        self.gameovers+=1
        for n,ck in set(self.recent):
            if self.n-n<=10:
                self.deadly[ck]+=1
        self.new_attempt(frame)

    # ---- perception
    def observe(self,arr,key):
        self.shape=arr.shape[:2]
        found=find_objects(arr)
        self.ok=found is not None
        if not self.ok:
            return
        objs,self.fg,self.bg=found
        self.arr=arr
        self.n+=1
        vanished=self.tracker.update(objs,key)
        av=self.avatar()
        if av is None:
            return
        rel,strength=response_vectors(av,self.rkeys)
        if rel and strength>=1.2 and not self.locked_ctl():
            self.ctl=rel
        moved={}
        mags=sorted(float(np.hypot(*d)) for q in av.samples.values() for d in q)
        real=max(1.5,.4*mags[-2]) if len(mags)>=2 else 1.5     # a real step is a good fraction of the biggest one
        for k in self.keys:
            if k is None or self.tap_only:
                continue
            ms=[d for d in av.samples.get(k,()) if np.hypot(*d)>=real]
            if len(ms)>=2:
                moved[k]=(float(np.median([d[0] for d in ms])),float(np.median([d[1] for d in ms])))
        if moved:
            step=float(np.median([np.hypot(*v) for v in moved.values()]))
            heading={"a":(-1,0),"d":(1,0),"w":(0,-1),"s":(0,1),"ArrowLeft":(-1,0),"ArrowRight":(1,0),
                     "ArrowUp":(0,-1),"ArrowDown":(0,1)}
            full={k:(heading[k][0]*step,heading[k][1]*step) for k in self.keys if k in heading}
            full.update(moved)          # what was actually seen beats the naming prior
            self.ctl=full
        if self.base_y is None or av.cy>self.base_y:
            self.base_y=av.cy
        if np.hypot(av.dx,av.dy)>=3 and not self.tap_only:
            px,py=int(round(av.cx-av.dx)),int(round(av.cy-av.dy))
            Hh,Ww=arr.shape[:2]
            if 1<=px<Ww-1 and 1<=py<Hh-1 and not any(self.touching(av,t,0) is False and False for t in []):
                patch=arr[py-1:py+2,px-1:px+2].reshape(-1,3).mean(axis=0)
                inside=abs(px-av.cx)<av.w/2+1 and abs(py-av.cy)<av.h/2+1
                if not inside and not any(np.abs(patch-w).max()<30 for w in self.walk) and len(self.walk)<8:
                    self.walk.append(patch)
        self.block_n+=1
        if self.block_n>=(50 if self.blocks<4 else 100):   # judge the policy after ~10 s at first, ~20 s later
            n0,c0,g0=self.block_start
            minutes=max(1e-3,(self.n-n0)/300.0)
            self.arm_value[self.arm].append(((self.consumed-c0)-4*(self.gameovers-g0))/minutes)
            self.blocks+=1
            self.block_n=0
            self.block_start=(self.n,self.consumed,self.gameovers)
            a,i=self.arm_value["avoid"],self.arm_value["intercept"]
            if len(a)<2 or len(i)<2:
                self.arm="intercept" if self.arm=="avoid" else "avoid"
            else:
                best="avoid" if sum(a[-3:])/len(a[-3:])>=sum(i[-3:])/len(i[-3:]) else "intercept"
                self.arm=("intercept" if best=="avoid" else "avoid") if self.blocks%6==0 else best
        for v in vanished:
            if v.id==av.id or not self.touching(av,v,3):
                continue
            reborn=any(t.ck==v.ck and t.id!=v.id and t.age<2 and abs(t.cx-v.cx)<25 and abs(t.cy-v.cy)<25
                       for t in self.tracker.live())
            Hh,Ww=self.shape
            ahead_x,ahead_y=v.cx+v.vx*1.5,v.cy+v.vy*1.5
            exited=(ahead_x-v.w/2<=1 or ahead_x+v.w/2>=Ww-1 or ahead_y-v.h/2<=Hh*.08 or ahead_y+v.h/2>=Hh-1)
            if not reborn and not exited:         # left through the edge of the screen: not eaten
                self.good[v.ck]+=1
                self.consumed+=1
        for t in self.tracker.live():
            if t.id!=av.id and not t.big and self.touching(av,t,0):
                self.tried[t.ck]+=1
                self.recent.append((self.n,t.ck))

    def locked_ctl(self):
        """Once every declared key has a strong, known effect, stop re-estimating."""
        return len(self.ctl)>=len(self.rkeys) and all(np.hypot(*v)>=1.5 for k,v in self.ctl.items() if k is not None) and self.n>60

    def touching(self,a,b,pad):
        return abs(a.cx-b.cx)<=(a.w+b.w)/2+pad and abs(a.cy-b.cy)<=(a.h+b.h)/2+pad

    def avatar(self):
        t=self.tracker.tracks.get(self.avatar_id)
        if t is not None and t.missed==0:
            self.snap=(t.color,t.area,t.cx,t.cy)
            self.missing=0
            return t
        self.missing+=1
        if self.snap is not None:
            color,area,x,y=self.snap
            best=None
            for c in self.tracker.live():
                if c.big or np.abs(c.color-color).max()>60 or not .5<c.area/max(1,area)<2:
                    continue
                d=float(np.hypot(c.cx-x,c.cy-y))
                # nearby: take it at once; after a few decisions of absence (a level change or a
                # respawn elsewhere) accept the same-looking blob from anywhere
                if (d<120 or self.missing>=3) and (best is None or d<best[0]):
                    best=(d,c)
            if best:
                self.avatar_id=best[1].id
                return best[1]
        if self.locked and self.snap is not None:
            return None             # keep waiting for it to reappear instead of guessing
        if self.n%3==0:
            aid,rel=pick_avatar(self.tracker,self.rkeys)
            if aid:
                self.avatar_id=aid
                self.ctl=rel
                self.locked=True
                return self.tracker.tracks[aid]
        return None

    def threat(self,t):
        """How much to stay away from this blob (0 = ignore)."""
        if self.scenery(t) or self.terrain(t):
            return 0.0
        if self.deadly[t.ck]>0 and self.good[t.ck]==0:
            return 3.0
        if self.good[t.ck]>0:
            return 0.0
        moving=t.speed()>=1.5
        if self.arm=="avoid" and moving and self.tried[t.ck]>0:
            return 1.5          # touched it before and it did not vanish: keep away
        return 0.0              # untouched kinds are explored, not feared (curiosity)

    def scenery(self,t):
        return t.big and t.speed()<1.0

    def terrain(self,t):
        """A blob coloured like the background or like ground the avatar has stood on is scenery."""
        if self.bg is not None and np.abs(t.color-self.bg).max()<40:
            return True
        return any(np.abs(t.color-w).max()<35 for w in self.walk)

    def attraction(self,t):
        if t.big or self.terrain(t):
            return 0.0              # big things are never goals; moving ones are threats, standing ones scenery
        if self.deadly[t.ck]>0 and self.good[t.ck]==0:
            return 0.0
        w=(1+3*self.good[t.ck])/(1+5*self.deadly[t.ck])
        if t.speed()>=1.5 and self.good[t.ck]==0:
            if self.tried[t.ck]==0:
                return w*.6     # curiosity: touch each new kind of moving thing once
            return w*.5 if self.arm=="intercept" else 0.0
        return w

    # ---- control
    def act(self):
        """Keys to hold this decision (a list, maybe empty), or None to fall back to blind exploring."""
        if not self.ok:
            return None
        av=self.avatar()
        if av is None:
            return None
        untried=[k for k in self.keys if av.resp.get(k,[0,0,0])[2]<2]
        if untried and self.n<80:
            return None
        H,W=self.shape
        others=[t for t in self.tracker.live() if t.id!=av.id and not self.scenery(t)]
        if self.tap_only:
            return self.tap_dodge(av,others)
        move={k:v for k,v in self.ctl.items() if k is not None and np.hypot(*v)>=1.5}
        if not move:
            return None
        axes=[ax for ax in (0,1) if any(abs(v[ax])>=1.5 for v in move.values())]
        if len(axes)==1:
            return self.one_axis(av,others,move,axes[0],W,H)
        return self.free(av,others,move,W,H)

    def tap_dodge(self,av,others):
        """One key (jump/flap). Press it when something closing in horizontally is about half an
        air-time away, and learn the air-time from the avatar's own jumps."""
        on_ground=av.cy>=(self.base_y or av.cy)-1.5
        if self.air_start is not None and on_ground and self.n-self.air_start>=2:
            air=self.n-self.air_start
            self.lead=air/2.0 if not self.lead_learned else .5*self.lead+.25*air
            self.lead_learned=True
            self.air_start=None
        if not on_ground:
            return []
        for t in sorted(others,key=lambda t:abs(t.cx-av.cx)):
            dx=t.cx-av.cx
            closing=-t.vx if dx>0 else t.vx
            if closing<1.5:
                continue
            ttc=abs(dx)/closing                  # centre to centre: aim the jump's apex at the obstacle
            if 0<=ttc<=self.lead+.5:
                self.air_start=self.n
                return [self.tap]
        return []

    def solid(self,av,px,py,ignore):
        """Fraction of the avatar-sized box at (px,py) that is not somewhere the avatar can stand,
        ignoring the avatar itself and `ignore` blobs. Walkable = colours it has been seen on;
        until it has moved, anything that is foreground counts as solid."""
        if self.fg is None:
            return 0.0
        H,W=self.fg.shape
        x0,x1=int(round(px-av.w/2)),int(round(px+av.w/2))
        y0,y1=int(round(py-av.h/2)),int(round(py+av.h/2))
        if x0<0 or y0<int(H*.08) or x1>W or y1>H:
            return 1.0
        if self.walk and self.arr is not None:
            patch=self.arr[y0:y1,x0:x1]
            ok=np.zeros(patch.shape[:2],dtype=bool)
            for w in self.walk:
                ok|=np.abs(patch-w).max(axis=2)<40
            box=~ok
        else:
            box=self.fg[y0:y1,x0:x1].copy()
        for t in [av]+list(ignore):
            bx0,bx1=int(round(t.cx-t.w/2))-x0-1,int(round(t.cx+t.w/2))-x0+1
            by0,by1=int(round(t.cy-t.h/2))-y0-1,int(round(t.cy+t.h/2))-y0+1
            box[max(0,by0):max(0,by1),max(0,bx0):max(0,bx1)]=False
        return float(box.mean()) if box.size else 1.0

    def plan(self,av,target,move,W,H):
        """Shortest key sequence to the target through free pixels (breadth-first search on the
        positions the keys can reach). Returns the first key, or None if no path is known."""
        if self.fg is None:
            return None
        start=(av.cx,av.cy)
        seen={(round(start[0]),round(start[1])):None}
        queue=deque([(start,None)])
        goal=max(3.0,.8*max(float(np.hypot(*v)) for v in move.values()))
        expansions=0
        deadline=time.perf_counter()+.06          # never spend more than 60 ms planning
        while queue and expansions<5000 and time.perf_counter()<deadline:
            (x,y),first=queue.popleft()
            expansions+=1
            if abs(x-target.cx)<=goal and abs(y-target.cy)<=goal:
                return first
            for k,(vx,vy) in move.items():
                nx,ny=x+vx,y+vy
                key=(round(nx),round(ny))
                if key in seen or not (2<=nx<W-3 and H*.1<=ny<H-3):
                    continue
                seen[key]=True
                if self.solid(av,nx,ny,[target])>.2:
                    continue
                queue.append(((nx,ny),first if first is not None else k))
        return None

    def candidates(self,move):
        return [(None,(0.0,0.0))]+[(k,v) for k,v in move.items()]

    def free(self,av,others,move,W,H):
        target=None
        best=0.0
        for t in others:
            w=self.attraction(t)
            if w<=0:
                continue
            d=float(np.hypot(t.cx-av.cx,t.cy-av.cy))
            s=w/(d+10)
            if s>best:
                best,target=s,t
        if target is not None and any(t.big for t in self.tracker.tracks.values() if t.missed==0):
            first=self.plan(av,target,move,W,H)
            if first is not None:
                return [first]
        scored=[]
        step=max(float(np.hypot(*v)) for v in move.values())
        self.visits[(round(av.cx/step),round(av.cy/step))]+=1
        for k,(vx,vy) in self.candidates(move):
            px=float(np.clip(av.cx+vx,2,W-3)); py=float(np.clip(av.cy+vy,H*.1,H-3))
            cost=0.0
            if target is not None:
                cost+=float(np.hypot(target.cx-px,target.cy-py))
            elif k is None:
                cost+=step*.6*(self.visits[(round(av.cx/step),round(av.cy/step))]+1)   # standing still gets old fast
            if k is not None:
                if self.solid(av,av.cx+vx,av.cy+vy,[target] if target is not None else [])>.2:
                    cost+=80.0                      # would walk into a wall, a block or off the screen
                cost+=step*.6*self.visits[(round((av.cx+vx)/step),round((av.cy+vy)/step))]
            for t in others:
                th=self.threat(t)
                if th<=0:
                    continue
                qx,qy=t.cx+t.vx*1.5,t.cy+t.vy*1.5
                rr=(av.w+t.w)/2+(av.h+t.h)/4+10
                d=float(np.hypot(px-qx,py-qy))
                if d<rr:
                    cost+=th*(rr-d)*4
            scored.append((cost,k))
        scored.sort(key=lambda x:(x[0],x[1] is not None))
        none_cost=[c for c,k in scored if k is None][0]
        cost,k=scored[0]
        if k is not None and none_cost-cost<1.0 and target is not None:
            k=None
        return [k] if k else []

    def one_axis(self,av,others,move,ax,W,H):
        cross=1-ax
        pos=lambda t:(t.cx,t.cy)
        avc=pos(av)
        goal=None
        approaching=[]
        for t in others:
            v=(t.vx,t.vy)
            gap=avc[cross]-pos(t)[cross]
            if abs(v[cross])>=1.5 and gap*v[cross]>0:
                ttc=abs(gap)/abs(v[cross])
                approaching.append((ttc,t))
        approaching.sort(key=lambda x:x[0])
        if self.arm=="intercept" and approaching:
            ttc,t=approaching[0]
            goal=pos(t)[ax]+(t.vx,t.vy)[ax]*ttc
        elif self.arm=="avoid" and approaching:
            ttc,t=approaching[0]
            if ttc<=6:
                predicted=pos(t)[ax]+(t.vx,t.vy)[ax]*ttc
                half=(av.w if ax==0 else av.h)/2+(t.w if ax==0 else t.h)/2+4
                if abs(predicted-avc[ax])<half:
                    # step away from the predicted impact point, the cheaper way
                    goal=predicted+(half+4)*(1 if avc[ax]>=predicted else -1)
        if goal is None:
            best=None
            for t in others:
                w=self.attraction(t)
                if w<=0 or t.speed()>=1.5 and self.arm=="avoid":
                    continue
                d=abs(pos(t)[cross]-avc[cross])
                if best is None or d<best[0]:
                    best=(d,t)
            if best:
                goal=pos(best[1])[ax]
        if goal is None:
            return []
        err=goal-avc[ax]
        keys=[(k,v[ax]) for k,v in move.items() if abs(v[ax])>=1.5]
        if abs(err)<max(abs(s) for _,s in keys)*.6:
            return []
        k=max(keys,key=lambda kv:kv[1]*err)[0]
        return [k]


class Agent:
    def __init__(self):
        self.last=float("inf")
        self.config=None
        self.previous=None

    def reset_attempt(self):
        if getattr(self,"pilot",None) is not None:
            self.pilot.new_attempt(getattr(self,"frame",0))
            self.pkey=None
        self.prev_band=None
        self.click_n=getattr(self,"click_n",Counter())
        self.click_dead=getattr(self,"click_dead",Counter())
        self.click_log=deque(maxlen=8)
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
            keys=self.config.move_keys or self.config.directions
            self.pilot=Pilot(keys,self.config.tap) if self.config.mode=="explore" and (keys or self.config.tap) else None
            self.pkey=None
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
        pilot=getattr(self,"pilot",None)
        if pilot is not None:
            pilot.observe(arr,self.pkey)
        action=self.explore_blind(arr,r,g,b)
        self.pkey=self.key_of(action)
        return action

    def click_target(self,arr):
        """Pointer games: click the things the detector sees, newest and least-clicked first, and
        learn which kinds of thing are followed by a game over (decoys) so they get left alone."""
        found=find_objects(arr)
        if found is None:
            return None
        objs,_,bg=found
        cands=[]
        for o in objs:
            if o["big"] or np.abs(o["color"]-bg).max()<40 or o["area"]<20:
                continue
            ck_=ckey(o["color"])
            clicks=self.click_n[ck_]
            if clicks>=3 and self.click_dead[ck_]>=2 and self.click_dead[ck_]/clicks>=.3:
                continue                                   # kind that keeps ending the game
            cands.append((self.visits[(round(o["cx"]/30),round(o["cy"]/30))]+0.2*clicks,o,ck_))
        if not cands:
            return None
        _,o,ck_=min(cands,key=lambda c:c[0])
        self.visits[(round(o["cx"]/30),round(o["cy"]/30))]+=1
        self.click_n[ck_]+=1
        self.click_log.append((self.attempt_steps,ck_))
        return Action("click",self.native(o["cx"],o["cy"],arr))

    def key_of(self,action):
        """The single move key (or the tap key alone) an action pressed, for response learning."""
        if action.tool=="press_key":
            keys=[action.params.get("key")]
        elif action.tool=="sequence":
            keys=action.params["steps"][0].get("keys",[])
        else:
            return None
        pilot=getattr(self,"pilot",None)
        if pilot is None:
            return None
        moves=[k for k in keys if k in pilot.keys]
        if len(moves)==1 and (pilot.tap_only or not pilot.tap or pilot.tap not in keys):
            return moves[0]
        return None

    def explore_blind(self,arr,r,g,b):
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
        if diff>=.3 and getattr(self,"pilot",None) is not None:
            self.pilot.in_over=False
        key=cfg.restart_key or (cfg.opener if cfg.opener not in ("","click") else "")
        if self.static>=8 and n-self.last_nudge>=10:
            self.last_nudge=n
            self.static=0
            pilot=getattr(self,"pilot",None)
            for t0,ck_ in set(self.click_log):
                if n-t0<=6:
                    self.click_dead[ck_]+=1
            self.click_log.clear()
            if pilot is not None and not pilot.in_over:
                pilot.in_over=True
                pilot.game_over(self.frame)
            if key:
                self.note["intent"]="frozen screen: restart"
                return Action("press_key",{"key":key})
            if cfg.pointer:
                self.note["intent"]="frozen screen: probe button"
                return self.menu_probe(arr)
            # nothing in the brief says how to continue: try the usual suspects in turn
            self.unstick=(getattr(self,"unstick",-1)+1)%4
            self.note["intent"]="frozen screen: try a key"
            if self.unstick==3:
                return Action("click",self.native(W//2,H//2,arr))
            return Action("press_key",{"key":["Space","Enter","r"][self.unstick]})
        if cfg.opener not in ("","click") and n-self.last_open>=25:
            self.last_open=n
            self.note["intent"]="start key again"
            return Action("press_key",{"key":cfg.opener})
        pilot=getattr(self,"pilot",None)
        if pilot is not None:
            held=pilot.act()
            if held is not None:
                self.note["intent"]="pilot "+pilot.arm
                held=list(held)
                if cfg.tap and not pilot.tap_only and (cfg.hold_fire or n%2==0) and cfg.tap not in held:
                    held.append(cfg.tap)
                if not held:
                    return Action("skip")
                return Action("sequence",{"steps":[{"keys":held,"duration_frames":3},{"duration_frames":0}]})
        if cfg.tap and n%4==1 and not (cfg.hold_fire and (cfg.move_keys or cfg.directions)):
            return Action("press_key",{"key":cfg.tap})
        keys=cfg.move_keys or cfg.directions
        if keys:
            if cfg.hold_fire and cfg.tap:
                return Action("sequence",{"steps":[{"keys":[keys[(n//6)%len(keys)],cfg.tap],"duration_frames":3},{"duration_frames":0}]})
            return motion(keys[(n//6)%len(keys)],3)
        if cfg.pointer and n%3==1:
            click=self.click_target(arr)
            if click is not None:
                return click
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
