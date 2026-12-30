"""Pure, read-only DFU coach state. Only fresh matching USB scans confirm."""
from dataclasses import dataclass
import math
import dfu_coach as core

# Physical appearance is independent of DFU sequence. Only known model identifiers
# are automatically classified; unknown models need an explicit layout choice.
KNOWN = {}
def _add(codes, name, asset, family):
    for code in codes.split():
        KNOWN[code]=(name,asset,family)
H="home-button-phone.png"
F="face-id-phone.png"
S="Face ID / iPhone 8+"
_add("iPhone10,3 iPhone10,6","iPhone X",F,S)
_add("iPhone10,1 iPhone10,4","iPhone 8",H,S)
_add("iPhone10,2 iPhone10,5","iPhone 8 Plus",H,S)
_add("iPhone12,8","iPhone SE (2nd generation)",H,S)
_add("iPhone14,6","iPhone SE (3rd generation)",H,S)
_add("iPhone9,1 iPhone9,3","iPhone 7",H,"iPhone 7")
_add("iPhone9,2 iPhone9,4","iPhone 7 Plus",H,"iPhone 7")
for code,name in core.NAMES.items():
    if code not in KNOWN: _add(code,name,H,core.family_for(code))
for codes,name in [
 ("iPhone5,1 iPhone5,2","iPhone 5"),("iPhone5,3 iPhone5,4","iPhone 5c"),
 ("iPhone6,1 iPhone6,2","iPhone 5s"),("iPhone7,1","iPhone 6 Plus"),("iPhone7,2","iPhone 6"),
]:
    _add(codes,name,H,"Home")
for codes,name in [
 ("iPhone11,2","iPhone XS"),("iPhone11,4 iPhone11,6","iPhone XS Max"),
 ("iPhone11,8","iPhone XR"),("iPhone12,1","iPhone 11"),("iPhone12,3","iPhone 11 Pro"),
 ("iPhone12,5","iPhone 11 Pro Max"),("iPhone13,1","iPhone 12 mini"),("iPhone13,2","iPhone 12"),
 ("iPhone13,3","iPhone 12 Pro"),("iPhone13,4","iPhone 12 Pro Max"),
 ("iPhone14,4","iPhone 13 mini"),("iPhone14,5","iPhone 13"),
 ("iPhone14,2","iPhone 13 Pro"),("iPhone14,3","iPhone 13 Pro Max"),
 ("iPhone14,7","iPhone 14"),("iPhone14,8","iPhone 14 Plus"),("iPhone15,2","iPhone 14 Pro"),
 ("iPhone15,3","iPhone 14 Pro Max"),("iPhone15,4","iPhone 15"),("iPhone15,5","iPhone 15 Plus"),
 ("iPhone16,1","iPhone 15 Pro"),("iPhone16,2","iPhone 15 Pro Max"),
 ("iPhone17,3","iPhone 16"),("iPhone17,4","iPhone 16 Plus"),("iPhone17,1","iPhone 16 Pro"),
 ("iPhone17,2","iPhone 16 Pro Max"),("iPhone17,5","iPhone 16e"),
]:
    _add(codes,name,F,S)

CHOICES={
 "iPhone with Face ID":(F,S),
 "iPhone 8 / SE (2nd/3rd gen)":(H,S),
 "iPhone 7":(H,"iPhone 7"),
 "Older iPhone with Home":(H,"Home"),
 "iPad without Home":(None,"iPad without Home"),
 "iPad with Home":(None,"iPad with Home"),
}
def step_buttons(family,product,index):
    """Action semantics track the validated physical sequence, not prose parsing."""
    if family==S:
        seq=((("up","tap"),),(("down","tap"),),(("side","hold"),),(("side","hold"),("down","hold")),(("side","release"),("down","hold")))
    elif family=="iPhone 7":
        seq=((("side","hold"),("down","hold")),(("side","release"),("down","hold")))
    elif family=="Home":
        # iPhone 6/6s have side power; SE1 and older models have top power.
        power="side" if product in ("iPhone7,1","iPhone7,2","iPhone8,1","iPhone8,2") else "power_top"
        seq=((("home","hold"),(power,"hold")),((power,"release"),("home","hold")))
    elif family=="iPad without Home":
        seq=((("up","tap"),),(("down","tap"),),(("power_top","hold"),),(("power_top","hold"),("down","hold")),(("power_top","release"),("down","hold")))
    elif family=="iPad with Home":
        seq=((("home","hold"),("power_top","hold")),(("power_top","release"),("home","hold")))
    else:return ()
    return seq[index] if 0<=index<len(seq) else ()

@dataclass(frozen=True)
class View:
    phase:str
    title:str
    mode:str
    asset:str|None
    family:str|None
    active:bool
    confirmed:bool
    can_start:bool
    unknown:bool
    instruction:str
    step:int
    total:int
    remaining:float|None
    progress:int
    can_next:bool
    highlight:tuple=()
    ios_version:str|None=None
    version_source:str=""

class Coach:
    def __init__(self):
        self.rows=[]; self.error=None; self.seq=-1; self.ts=-1.; self.product=None
        self.identity=None; self.selected=None; self.confirm=core.Confirmation()
        self.ios_version=None;self.version_source="";self.last_version=None
        self.confirmed=False; self.active=False; self.steps=[]; self.i=0
        self.deadline=None; self.finished=False; self.transition_since=None;self.pending_visual=None;self.preparing=False;self.black_deadline=None;self.failure=""
    def _fresh(self,now):
        return math.isfinite(now) and 0<=now-self.ts<=10 and not self.error
    def _known(self):
        return KNOWN.get(self.product)
    def _layout(self):
        if self._known():return self._known()[1:]
        return (None,None)
    def reset(self):
        self.active=False; self.steps=[]; self.i=0; self.deadline=None; self.finished=False; self.transition_since=None;self.pending_visual=None;self.preparing=False;self.black_deadline=None;self.failure=""
    def observe(self,rows,product,seq,ts,error=None,version=None,continuity=None):
        if seq<=self.seq or not math.isfinite(ts) or ts<=self.ts:return
        self.seq=seq; self.ts=ts; self.error=error
        rows=list(rows) if not error else []
        identity=rows[0].identity if len(rows)==1 else None
        if not rows and self.active and self.preparing:
            self.reset()
        if not rows and self.active and self.black_deadline is not None and not error:
            if ts<self.black_deadline:
                self.i+=1;self._enter(ts)
            else:
                self.reset();self.failure="Screen transition not detected. Release buttons and restart."
        if not rows and (self.active or self.finished) and not error and (self.deadline is not None or self.transition_since is not None):
            if self.transition_since is None:self.transition_since=ts
            self.rows=[]; self.confirmed=self.confirm.update([])
            return
        if identity!=self.identity:
            visual=None
            if len(rows)==1 and rows[0].mode=="DFU" and (self.active or self.finished) and self.product and (product is None or product==self.product):
                last_asset,last_family=self._layout()
                guide_index=min(self.i,max(0,len(self.steps)-1))
                visual=(last_asset,last_family,self.product,step_buttons(last_family,self.product,guide_index))
            self.reset(); self.pending_visual=visual;self.selected=None; self.product=None;self.ios_version=None;self.version_source=""
        self.transition_since=None
        self.identity=identity; self.rows=rows
        if identity is not None and product is not None:
            self.product=product
            from xray_apple_identity import VERSION
            if isinstance(version,str) and VERSION.fullmatch(version):
                self.ios_version=version;self.version_source="verified"
                self.last_version=(product,continuity,version) if type(continuity) is int and continuity>0 else None
            elif self.last_version and type(continuity) is int and (product,continuity)==self.last_version[:2]:
                self.ios_version=self.last_version[2];self.version_source="last verified"
            else:
                self.ios_version=None;self.version_source=""

        self.confirmed=self.confirm.update(rows)
        if self.confirmed:
            visual=self.pending_visual;self.reset();self.pending_visual=visual
        elif len(rows)!=1 or error:self.reset()
    def start(self,now):
        if not self._fresh(now) or len(self.rows)!=1 or self.rows[0].mode=="DFU" or self.confirmed:return False
        family=self._layout()[1]
        if not family:return False
        steps=core.guide_for(family)
        # Clicking Start is the readiness confirmation; do not hide the hold timer behind another click.
        if not steps:return False
        self.steps=steps; self.active=True; self.finished=False;self.i=0;self.preparing=True;self.deadline=now+5;self.black_deadline=None;self.failure=""
        return True
    def _enter(self,now):
        self.black_deadline=None
        if self.i>=len(self.steps):
            self.active=False;self.deadline=None;self.finished=True
        else:
            duration=self.steps[self.i][1]
            self.deadline=now+duration if duration else None
            if duration is None:self.black_deadline=now+20
    def next(self,now):
        # No manual skip; every step is advanced by timer or observation.
        return False
    def tick(self,now):
        if not self._fresh(now) or (self.transition_since is not None and now-self.transition_since>15):
            self.reset();self.confirm.update([]);self.confirmed=False
        elif self.active and self.black_deadline is not None and now>=self.black_deadline:
            self.reset();self.failure="Screen transition not detected. Release buttons and restart."
        elif self.active and self.deadline is not None and now>=self.deadline:
            if self.preparing:self.preparing=False
            else:self.i+=1
            self._enter(now)
    def view(self,now):
        self.tick(now)
        def v(phase,title,mode="",asset=None,family=None,active=False,confirmed=False,can_start=False,unknown=False,instruction="",step=0,total=0,remaining=None,progress=0,can_next=False,highlight=(),ios_version=None,version_source=""):
            return View(phase,title,mode,asset,family,active,confirmed,can_start,unknown,instruction,step,total,remaining,progress,can_next,highlight,ios_version if ios_version is not None else (self.ios_version if phase in ("detected","coaching","waiting","verifying","confirmed") else None),version_source or (self.version_source if phase in ("detected","coaching","waiting","verifying","confirmed") else ""))
        if not self._fresh(now):
            return v("discovery","Looking for your device",instruction=self.error or "Waiting for a fresh USB observation...")
        if len(self.rows)==0 and (self.active or self.finished) and self.transition_since is not None:
            asset,family=self._layout()
            guide_index=min(self.i,len(self.steps)-1)
            txt,duration=self.steps[guide_index];left=max(0,self.deadline-now) if self.deadline is not None else None
            if self.finished:txt="Waiting for DFU confirmation. Keep the device connected."
            return v("transition","USB transition",asset=asset,family=family,active=True,instruction=txt,step=guide_index+1,total=len(self.steps),remaining=left,progress=min(99,int(100*self.i/len(self.steps))),highlight=step_buttons(family,self.product,guide_index))
        if len(self.rows)==0:return v("discovery","Looking for your device",instruction="Connect your iPhone or iPad using USB.")
        if len(self.rows)>1:return v("ambiguous","Multiple devices detected",instruction="Disconnect the extra Apple devices to continue.")
        ep=self.rows[0];known=self._known();asset,family=self._layout()
        title=known[0] if known else (self.product or "Apple mobile device")
        if ep.mode=="DFU" and self.pending_visual and not asset:
            asset, family=self.pending_visual[:2]
        if self.confirmed:return v("confirmed",title,ep.mode,asset,family,confirmed=True,instruction="DFU confirmed by two fresh USB observations. You may release the buttons.",progress=100)
        if ep.mode=="DFU":return v("verifying",title,ep.mode,asset,family,instruction="DFU detected. Keep holding until confirmation." if self.pending_visual else "DFU detected. Checking again...",highlight=self.pending_visual[3] if self.pending_visual else ())
        if self.active and self.preparing:
            return v("preparing",title,ep.mode,asset,family,True,instruction="Get ready. Keep USB connected and position your fingers.",step=0,total=len(self.steps),remaining=max(0,self.deadline-now),progress=0)
        if self.active:
            txt,duration=self.steps[self.i]; left=max(0,self.deadline-now) if self.deadline is not None else None
            hi=step_buttons(family,self.product,self.i)
            progress=min(99,int(100*(self.i+(1-left/duration if duration and left is not None else 0))/len(self.steps)))
            return v("coaching",title,ep.mode,asset,family,True,instruction=txt,step=self.i+1,total=len(self.steps),remaining=left,progress=progress,can_next=False,highlight=hi)
        if self.finished:return v("waiting",title,ep.mode,asset,family,can_start=True,instruction="Guide finished. Waiting for USB DFU detection. If not detected, restart.",progress=99)
        return v("detected",title,ep.mode,asset,family,can_start=bool(family),unknown=not bool(known),instruction=(self.failure or "Follow the on-screen steps.") if family else "Identifying device automaticallyâ€¦ Reconnect if identification does not complete.")
