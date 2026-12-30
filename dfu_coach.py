"""TTG DFU Coach â€” non-destructive, local Apple USB observation and physical-button guidance."""
from __future__ import annotations
import json, os, re, subprocess, sys, threading, time
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Endpoint:
    identity: str
    mode: str
    name: str

_NORMAL={0x1290,0x1291,0x1292,0x1293,0x1294,0x1296,0x1297,0x1298,0x1299,0x129A,0x129C,0x12A0,0x12A1,0x12A2,0x12A3,0x12A4,0x12A5,0x12A6,0x12A7,0x12A8,0x12A9,0x12AA,0x12AB,0x12AC,0x12AD,0x12AE,0x12AF}
_RECOVERY={0x1280,0x1281,0x1282,0x1283}
def parse_usb(rows):
    if not isinstance(rows,list): return []
    unique={}
    for row in rows:
        if not isinstance(row,dict): continue
        raw=row.get("id")
        if not isinstance(raw,str): continue
        m=re.fullmatch(r"USB\\VID_05AC&PID_([0-9A-F]{4})\\[^\\]+",raw,re.I)
        if not m: continue
        pid=int(m[1],16)
        mode="DFU" if pid==0x1227 else "Recovery" if pid in _RECOVERY else "Normal" if pid in _NORMAL else ""
        if mode: unique[raw.upper()]=Endpoint(raw.upper(),mode,str(row.get("name") or "Apple mobile device")[:120])
    return list(unique.values())

class Confirmation:
    def __init__(self): self.last=None; self.count=0
    def update(self,rows):
        if len(rows)!=1 or rows[0].mode!="DFU":
            self.last=None; self.count=0; return False
        key=rows[0].identity
        self.count=self.count+1 if self.last==key else 1
        self.last=key
        return self.count>=2

def extract_product(txt):
    m=re.search(r"(?im)^\s*(?:PRODUCT|ProductType)\s*:\s*((?:iPhone|iPad|iPod)\d+,\d+)\s*$",txt)
    if m: return m[1]
    val=txt.strip()
    return val if re.fullmatch(r"(?:iPhone|iPad|iPod)\d+,\d+",val) else None

def family_for(product):
    m=re.fullmatch(r"iPhone(\d+),(\d+)", product or "")
    if m:
        major=int(m[1])
        if 1<=major<=8:return "Home"
        if major==9:return "iPhone 7"
        if 10<=major<=30:return "Face ID / iPhone 8+"
    return None

FAMILIES=("Face ID / iPhone 8+","iPhone 7","Home","iPad without Home","iPad with Home")
NAMES={"iPhone10,3":"iPhone X (Global)","iPhone10,6":"iPhone X","iPhone10,1":"iPhone 8","iPhone10,4":"iPhone 8","iPhone10,2":"iPhone 8 Plus","iPhone10,5":"iPhone 8 Plus","iPhone8,1":"iPhone 6s","iPhone8,2":"iPhone 6s Plus","iPhone8,4":"iPhone SE (1st generation)","iPhone9,1":"iPhone 7","iPhone9,3":"iPhone 7","iPhone9,2":"iPhone 7 Plus","iPhone9,4":"iPhone 7 Plus"}

def guide_for(family):
    if family in ("Face ID / iPhone 8+","iPad without Home"):
        top=family=="iPad without Home"
        btn="Top" if top else "Side"
        first="volume button closest to Top" if top else "Volume Up"
        second="volume button farthest from Top" if top else "Volume Down"
        return [
            ("Keep the USB cable connected. Click Next when ready.",None),
            (f"Quickly press and release {first}.",None),
            (f"Quickly press and release {second}.",None),
            (f"Hold {btn} until the screen turns black. Click Next as it turns black.",None),
            (f"Keep holding {btn} and hold {second} together.",5),
            (f"Release {btn}; keep holding {second}. Watch for DFU confirmation.",10),
        ]
    if family=="iPhone 7":
        return [("Keep USB connected. Click Next when ready.",None),("Hold Side and Volume Down together.",8),("Release Side; keep holding Volume Down.",10)]
    if family in ("Home","iPad with Home"):
        return [("Keep USB connected. Click Next when ready.",None),("Hold Home and Power together.",10),("Release Power; keep holding Home.",10)]
    return []

_PS=r"""
$ErrorActionPreference='Stop'
$rows=@(Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -match '^USB\\VID_05AC&PID_'} | ForEach-Object {[pscustomobject]@{id=$_.InstanceId;name=$_.FriendlyName}})
ConvertTo-Json -InputObject $rows -Compress
"""
def _run(argv, timeout=8):
    p=subprocess.run(argv,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if p.returncode: raise RuntimeError("Read-only device query failed")
    return p.stdout
def scan_windows():
    if os.name!="nt": raise RuntimeError("Windows USB detector required")
    exe=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    return parse_usb(json.loads(_run([str(exe),"-NoProfile","-NonInteractive","-Command",_PS])))
def model_for(ep):
    # Fixed read-only query only. Portable fallback remains truthful if provider absent.
    local=Path(sys.executable).parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parent
    roots=[local/"apple"]
    configured=os.environ.get("DFU_COACH_APPLE_TOOLS")
    if configured:roots.append(Path(configured))
    name="ideviceinfo.exe" if ep.mode=="Normal" else "irecovery.exe"
    args=["-s","-k","ProductType"] if ep.mode=="Normal" else ["-q"]
    for root in roots:
        path=root/name
        if path.is_file():
            try:return extract_product(_run([str(path),*args],6))
            except (OSError,subprocess.SubprocessError,RuntimeError):return None
    return None

def gui():
    import tkinter as tk
    from tkinter import ttk
    from queue import Queue, Empty
    root=tk.Tk();root.title("TTG DFU Coach");root.geometry("590x580");root.minsize(500,510);root.configure(bg="#11111d")
    s=ttk.Style(root);s.theme_use("clam");s.configure("TCombobox",padding=6)
    def label(txt,size=12,color="#e6e5f5",**kw):
        return tk.Label(root,text=txt,bg="#11111d",fg=color,font=("Segoe UI",size),**kw)
    label("TTG  |  DFU Coach",22,"#a99bff").pack(anchor="w",padx=22,pady=(18,3))
    device=label("Detecting Apple USB devices...",13,"#b5eaff",justify="left",wraplength=530);device.pack(anchor="w",padx=22,pady=(0,10))
    banner=label("Waiting for live USB recognition",13,"#e6e5f5",justify="left",wraplength=530);banner.pack(anchor="w",padx=22)
    label("Button layout (detected when available)",10).pack(anchor="w",padx=22,pady=(14,3))
    fam=tk.StringVar(value="Select device layout")
    select=ttk.Combobox(root,textvariable=fam,values=FAMILIES,state="readonly",width=34);select.pack(anchor="w",padx=22)
    row=label("Connect exactly one Apple mobile device.",16,"#efedff",justify="left",wraplength=525);row.pack(anchor="w",padx=22,pady=(20,8))
    progress=ttk.Progressbar(root,mode="determinate",maximum=100,length=460);progress.pack(fill="x",padx=22,pady=8)
    clock=label("",14,"#a99bff");clock.pack(anchor="w",padx=22)
    buttons=tk.Frame(root,bg="#11111d");buttons.pack(anchor="w",padx=22,pady=14)
    def button(title,fn):return tk.Button(buttons,text=title,command=fn,bg="#654dda",fg="white",activebackground="#806aff",activeforeground="white",font=("Segoe UI",11),relief="flat",padx=13,pady=6)
    foot=label("DFU is confirmed only by two fresh USB observations. The timer never confirms DFU. No flashing or device modification.",10,"#bcb9d0",justify="left",wraplength=530);foot.pack(side="bottom",anchor="w",padx=22,pady=16)
    q=Queue();stop=threading.Event();confirmation=Confirmation();state={"rows":[],"active":False,"steps":[],"i":0,"deadline":None,"confirmed":False,"last_product":None,"scanning":True}
    def worker():
        previous=None; product=None
        while not stop.is_set():
            try:
                rows=scan_windows()
                key=(rows[0].identity,rows[0].mode) if len(rows)==1 else None
                if key!=previous:
                    previous=key;product=model_for(rows[0]) if key else None
                q.put((rows,product,None))
            except Exception:
                previous=None;product=None;q.put(([],None,"USB detection unavailable; retrying"))
            stop.wait(2)
    def show_step():
        i=state["i"];steps=state["steps"]
        if i>=len(steps):
            state["active"]=False;state["deadline"]=None;row.config(text="Waiting for actual DFU detection. If not detected, restart the guide.");clock.config(text="");progress["value"]=100;return
        txt,duration=steps[i];row.config(text=f"{i+1}/{len(steps)}  {txt}")
        state["deadline"]=time.monotonic()+duration if duration else None
        clock.config(text=f"{duration}s" if duration else "Click Next after this action")
        nextbutton.config(state="disabled" if duration else "normal")
        progress["value"]=int(i*100/len(steps))
    def start():
        if len(state["rows"])!=1 or state["confirmed"]:return
        steps=guide_for(fam.get())
        if not steps:row.config(text="Select the correct device button layout first.");return
        state.update(active=True,steps=steps,i=0);show_step()
    def advance():
        if state["active"] and state["deadline"] is None:
            state["i"]+=1;show_step()
    def cancel():
        state.update(active=False,deadline=None);row.config(text="Guide stopped. No device action was taken.");clock.config(text="");progress["value"]=0
    startbutton=button("Start guide",start);startbutton.pack(side="left",padx=(0,8))
    nextbutton=button("Next",advance);nextbutton.pack(side="left",padx=(0,8));nextbutton.config(state="disabled")
    button("Stop / Reset",cancel).pack(side="left")
    def update():
        try:
            while True:
                rows,product,error=q.get_nowait();state["rows"]=rows
                ok=confirmation.update(rows);state["confirmed"]=ok
                if error:device.config(text=error);banner.config(text="DFU not verified",fg="#f4be67")
                elif not rows:device.config(text="No Apple mobile USB device detected");banner.config(text="Not confirmed",fg="#f4be67")
                elif len(rows)!=1:device.config(text="Multiple Apple mobile USB devices â€” disconnect extras");banner.config(text="Ambiguous â€” DFU not confirmed",fg="#f4be67");cancel()
                else:
                    ep=rows[0]; title=NAMES.get(product,product) if product else ep.name
                    device.config(text=f"{title}  |  {ep.mode}"+("  |  "+product if product and product!=title else ""))
                    banner.config(text="âœ“ DFU MODE CONFIRMED" if ok else "DFU detected; verifying again..." if ep.mode=="DFU" else f"{ep.mode} mode â€” DFU not yet confirmed",fg="#71f5a4" if ok else "#f4be67")
                    if product and not state["active"] and product!=state["last_product"]:
                        state["last_product"]=product;f=family_for(product)
                        fam.set(f or "Select device layout")
                    if ok:
                        state.update(active=False,deadline=None);row.config(text="DFU detected and confirmed by the USB device. You may release the buttons.");progress["value"]=100;clock.config(text="Confirmed");nextbutton.config(state="disabled")
                startbutton.config(state="normal" if len(rows)==1 and not ok and not error else "disabled")
        except Empty:pass
        if state["active"] and state["deadline"] is not None:
            left=max(0,state["deadline"]-time.monotonic())
            clock.config(text=f"{left:.1f}s")
            if left<=0:
                state["i"]+=1;show_step()
        root.after(100,update)
    def close():stop.set();root.destroy()
    root.protocol("WM_DELETE_WINDOW",close);threading.Thread(target=worker,daemon=True).start();root.after(100,update);root.mainloop()

if __name__=="__main__":
    if "--observe-only" in sys.argv:
        try:
            rows=scan_windows()
            result=json.dumps([{"mode":x.mode,"product":model_for(x) if len(rows)==1 else None} for x in rows])
            if sys.stdout is not None: print(result)
            elif getattr(sys,"frozen",False):
                out=Path(sys.executable).parent/"DFU-OBSERVATION.json"
                with out.open("x",encoding="utf-8") as stream:stream.write(result)
        except Exception:
            print("USB detection unavailable");sys.exit(2)
    else:gui()
