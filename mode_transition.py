"""Local physical restart guidance; no device command is sent by this module."""
from dataclasses import dataclass
import math

def exit_steps(family,product):
    if family=="Face ID / iPhone 8+":
        return [("Quickly press and release Volume Up.",1.5,(("up","tap"),)),
                ("Quickly press and release Volume Down.",1.5,(("down","tap"),)),
                ("Hold Side until the Apple logo appears, then release.",None,(("side","hold"),))]
    if family=="iPad without Home":
        return [("Quickly press and release the volume button closest to Top.",1.5,(("up","tap"),)),
                ("Quickly press and release the volume button farthest from Top.",1.5,(("down","tap"),)),
                ("Hold Top until the Apple logo appears, then release.",None,(("power_top","hold"),))]
    if family=="iPhone 7":
        return [("Hold Side and Volume Down until the Apple logo appears, then release.",None,(("side","hold"),("down","hold")))]
    if family in ("Home","iPad with Home"):
        side=product in ("iPhone7,1","iPhone7,2","iPhone8,1","iPhone8,2")
        power="side" if side else "power_top"
        label="Side" if side else "Top"
        return [(f"Hold Home and {label} until the Apple logo appears, then release.",None,(("home","hold"),(power,"hold")))]
    return []

class ExitGuide:
    def __init__(self,mode,product,family,asset,title,now,continuity=None):
        if mode not in ("Recovery","DFU") or not product or not asset:
            raise ValueError("Exit requires a known physical button family")
        self.steps=exit_steps(family,product)
        if not self.steps:raise ValueError("Unknown restart sequence")
        self.mode=mode;self.product=product;self.family=family;self.asset=asset;self.title=title
        self.continuity=continuity
        self.start=now;self.last_ts=now;self.last_seq=-1
        self.step=-1;self.deadline=now+5;self.timeout=now+65
        self.count=0;self.normal_identity=None;self.confirmed=False;self.failed=False
        self.failure=""
    def _fail(self,message):
        self.failed=True;self.confirmed=False;self.failure=message;self.count=0
    def observe(self,rows,product,seq,ts,error=None,continuity=None):
        if seq<=self.last_seq or not math.isfinite(ts) or ts<=self.last_ts:return
        self.last_seq=seq;self.last_ts=ts
        if self.failed:return
        if error or len(rows)>1:
            self._fail("USB observation became ambiguous. Reconnect one device.");return
        if not rows:
            self.count=0;self.normal_identity=None;self.confirmed=False;return
        ep=rows[0]
        if product is not None and product!=self.product:
            self._fail("A different device was detected. Restart the guide.");return
        if self.continuity is not None and continuity is not None and continuity!=self.continuity:
            self._fail("Device continuity changed. Restart the guide.");return
        if ep.mode!="Normal" or product!=self.product:
            self.count=0;self.normal_identity=None;self.confirmed=False;return
        if self.continuity is not None and continuity!=self.continuity:
            self.count=0;self.confirmed=False;return
        self.count=self.count+1 if self.normal_identity==ep.identity else 1
        self.normal_identity=ep.identity;self.confirmed=self.count>=2
    def tick(self,now):
        if self.failed:return
        if now-self.last_ts>10 or (now>=self.timeout and not self.confirmed):
            self._fail("Normal mode not confirmed. Reconnect and retry.");return
        if self.confirmed:return
        if self.deadline is not None and now>=self.deadline:
            self.step+=1
            self.step=min(self.step,len(self.steps)-1)
            duration=self.steps[self.step][1]
            self.deadline=now+duration if duration else None
    def display(self,now):
        self.tick(now)
        if self.failed:return self.failure,(),None,0
        if self.confirmed:return "Normal USB mode confirmed. You can disconnect the device.",(),None,100
        if self.step<0:return "Get ready. Keep USB connected and position your fingers.",(),max(0,self.deadline-now),0
        text,duration,buttons=self.steps[self.step]
        if self.count:return "Normal mode detected. Checking USB again...",(),None,99
        remaining=max(0,self.deadline-now) if self.deadline is not None else None
        progress=min(99,int(100*self.step/len(self.steps)))
        return text,buttons,remaining,progress

def request_normal_recovery(endpoint,product,approved,root,scan,run,exists=lambda p:p.is_file()):
    """Single owner-confirmed stock recovery request; only existing paired device.
    Never pairs, restores or changes any security/boot configuration.
    """
    import re
    from xray_apple_identity import PRODUCT
    if approved is not True or endpoint.mode!="Normal" or not PRODUCT.fullmatch(product or ""):
        return "manual"
    names=("idevice_id.exe","idevicepair.exe","ideviceinfo.exe","ideviceenterrecovery.exe")
    listing,pair,info,enter=(root/name for name in names)
    def one():
        rows=scan()
        return len(rows)==1 and rows[0]==endpoint
    def ids():
        return [v.strip() for v in run([str(listing),"-l"],5).splitlines() if v.strip()]
    sent=False
    try:
        if not all(exists(root/name) for name in names) or not one():return "manual"
        selected=ids()
        if len(selected)!=1 or not re.fullmatch(r"[A-Fa-f0-9][A-Fa-f0-9-]{0,127}",selected[0]):return "manual"
        uid=selected[0]
        pairs={v.strip() for v in run([str(pair),"list"],5).splitlines() if v.strip()}
        if uid not in pairs:return "manual"
        if run([str(info),"-s","-u",uid,"-k","ProductType"],6).strip()!=product:return "manual"
        if not one() or ids()!=selected or not one():return "manual"
        sent=True
        run([str(enter),uid],8)
        return "requested"
    except Exception:
        return "uncertain" if sent else "manual"

class RecoveryRequest:
    def __init__(self,endpoint,product,family,asset,title,now,continuity=None):
        self.endpoint=endpoint;self.product=product;self.family=family;self.asset=asset;self.title=title
        self.continuity=continuity;self.last_ts=now;self.last_seq=-1;self.timeout=now+65
        self.status="pending";self.confirmed=False;self.failed=False;self.failure=""
        self.count=0;self.recovery_identity=None
    def result(self,status):
        if self.failed:return
        self.status=status
        if status=="manual":
            self.failed=True;self.confirmed=False
            self.failure="Automatic entry unavailable. Use the manual Recovery guide."
    def observe(self,rows,product,seq,ts,error=None,continuity=None):
        if seq<=self.last_seq or not math.isfinite(ts) or ts<=self.last_ts:return
        self.last_ts=ts;self.last_seq=seq
        if self.failed:return
        if error or len(rows)>1 or (product is not None and product!=self.product) or (self.continuity is not None and continuity is not None and continuity!=self.continuity):
            self.failed=True;self.confirmed=False;self.failure="Device observation changed. Reconnect one device.";return
        if not rows:
            self.count=0;self.confirmed=False;self.recovery_identity=None;return
        ep=rows[0]
        if ep.mode=="Normal" and ep!=self.endpoint:
            self.failed=True;self.confirmed=False;self.failure="Device changed. Reconnect and retry.";return
        if ep.mode!="Recovery" or product!=self.product or (self.continuity is not None and continuity!=self.continuity):
            self.count=0;self.confirmed=False;self.recovery_identity=None;return
        self.count=self.count+1 if self.recovery_identity==ep.identity else 1
        self.recovery_identity=ep.identity
        self.confirmed=self.status in ("requested","uncertain") and self.count>=2
    def tick(self,now):
        if not self.confirmed and not self.failed and (now>=self.timeout or now-self.last_ts>10):
            self.failed=True;self.failure="Recovery not confirmed. Reconnect and use the manual guide."
    def display(self,now):
        self.tick(now)
        if self.failed:return self.failure
        if self.confirmed:return "Recovery confirmed by two fresh USB observations."
        return "Requesting Recovery. Keep USB connected." if self.status=="pending" else "Waiting for Recovery USB. Keep the device connected."
