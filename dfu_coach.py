"""TTG DFU Coach \u2014 non-destructive, local Apple USB observation and physical-button guidance."""
from __future__ import annotations
import json, os, re, subprocess, sys, threading, time
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Endpoint:
    identity: str
    mode: str
    name: str

# Standard USBMux mobile-device product range; a ProductType is still required for guidance.
_NORMAL=set(range(0x1290,0x12B0))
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
    def __init__(self,mode="DFU"): self.last=None; self.count=0; self.mode=mode
    def update(self,rows):
        if len(rows)!=1 or rows[0].mode!=self.mode:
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
    from device_catalog import IPAD_MODELS
    if product in IPAD_MODELS:return IPAD_MODELS[product][2]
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
            (f"Quickly press and release {first}.",1.5),
            (f"Quickly press and release {second}.",1.5),
            (f"Hold {btn}. When the screen turns black, also hold {second} immediately.",None),
            (f"Keep holding {btn} and hold {second} together.",5),
            (f"Release {btn}; keep holding {second}. Watch for DFU confirmation.",10),
        ]
    if family=="iPhone 7":
        return [("Hold Side and Volume Down together.",8),("Release Side; keep holding Volume Down.",10)]
    if family=="iPad with Home":
        return [("Hold Home and Top together.",10),("Release Top; keep holding Home.",10)]
    if family=="Home":
        return [("Hold Home and Power together.",10),("Release Power; keep holding Home.",10)]
    return []

# Physical-button entry only, adapted from Apple Support 118430, "Turn off your
# iPhone" and "Put your device in recovery mode." No reset or restore steps.
# https://support.apple.com/en-us/118430
def recovery_guide_for(family):
    # Apple Support 108925: iPad uses the connected sequence, not the iPhone shortcut.
    if family=="iPad without Home":
        return [("Quickly press and release the volume button closest to Top.",1.5),
                ("Quickly press and release the volume button farthest from Top.",1.5),
                ("Hold Top until the cable/computer screen appears.",None)]
    if family=="iPad with Home":
        return [("Hold Home and Top together until the cable/computer screen appears.",None)]
    button={"Face ID / iPhone 8+":"Side","iPhone 7":"Volume Down","Home":"Home"}.get(family)
    if button is None:return []
    return [
        ("Unplug USB and turn off your iPhone.",None),
        (f"Once off, plug in holding {button}. Release at cable/computer screen.",None),
    ]

_PS=r"""
$ErrorActionPreference='Stop'
$rows=@(Get-PnpDevice -PresentOnly | Where-Object {$_.InstanceId -match '^USB\\VID_05AC&PID_'} | ForEach-Object {[pscustomobject]@{id=$_.InstanceId;name=$_.FriendlyName}})
ConvertTo-Json -InputObject $rows -Compress
"""
def _run(argv, timeout=8):
    p=subprocess.run(argv,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if p.returncode: raise RuntimeError("Read-only device query failed")
    return p.stdout
def parse_present_usb(multisz):
    return parse_usb([{"id":v,"name":"Apple mobile device"} for v in multisz.split("\0") if v.upper().startswith("USB\\VID_05AC&PID_")])
def scan_windows_legacy():
    if os.name!="nt": raise RuntimeError("Windows USB detector required")
    exe=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    return parse_usb(json.loads(_run([str(exe),"-NoProfile","-NonInteractive","-Command",_PS])))
def scan_windows():
    # Configuration Manager: enumerate present USB devnodes, never open devices.
    if os.name!="nt": raise RuntimeError("Windows USB detector required")
    import ctypes as C
    from ctypes import wintypes as W
    cfg=C.WinDLL("cfgmgr32")
    size=cfg.CM_Get_Device_ID_List_SizeW
    size.argtypes=[C.POINTER(W.ULONG),W.LPCWSTR,W.ULONG];size.restype=W.ULONG
    get=cfg.CM_Get_Device_ID_ListW
    get.argtypes=[W.LPCWSTR,W.LPWSTR,W.ULONG,W.ULONG];get.restype=W.ULONG
    flags=0x101  # CM_GETIDLIST_FILTER_ENUMERATOR | CM_GETIDLIST_FILTER_PRESENT
    for _ in range(3):
        count=W.ULONG()
        rc=size(C.byref(count),"USB",flags)
        if rc or not 0<count.value<=1048576:raise RuntimeError("USB enumeration unavailable")
        buf=C.create_unicode_buffer(count.value)
        rc=get("USB",buf,count.value,flags)
        if rc==0:return parse_present_usb(buf[:])
        if rc!=0x1A:raise RuntimeError("USB enumeration unavailable")
    raise RuntimeError("USB enumeration changed during read")
def model_details_for(ep,more=False):
    from xray_apple_identity import query_product_details, ProductEvidence
    local=Path(sys.executable).parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parent
    roots=[]
    configured=os.environ.get("DFU_COACH_APPLE_TOOLS")
    if configured:roots.append(Path(configured))
    bundle=getattr(sys,"_MEIPASS",None) if getattr(sys,"frozen",False) else None
    if bundle:roots.append(Path(bundle)/"apple")
    roots.append(local/"apple")
    required={"Normal":("idevice_id.exe","ideviceinfo.exe"),
              "Recovery":("irecovery.exe",),"DFU":("irecovery.exe",)}.get(ep.mode,())
    available=False
    for root in dict.fromkeys(roots):
        if not required or not all((root/name).is_file() for name in required):continue
        available=True
        try:
            evidence=query_product_details(ep.mode,root,_run,more=more)
            if evidence.product:return evidence
        except (OSError,subprocess.SubprocessError,RuntimeError):continue
    return ProductEvidence(None,status="identity_unavailable" if available else "helpers_missing")

def model_for(ep):
    return model_details_for(ep).product


def request_recovery_for(endpoint,product,approved,still_active=lambda:True):
    # State-changing requests use only the packaged vendor-protocol provider,
    # not configured user search paths or arbitrary executable overrides.
    from mode_transition import request_normal_recovery
    root=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))/"apple"
    def scan_if_active():
        if not still_active():raise RuntimeError('Request cancelled')
        return scan_windows()
    return request_normal_recovery(endpoint,product,approved,root,scan_if_active,_run)

def bundled_provider_inventory():
    import hashlib
    root=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))/"apple"
    return {name:hashlib.sha256((root/name).read_bytes()).hexdigest()
            for name in ("idevice_id.exe","ideviceinfo.exe","irecovery.exe","idevicepair.exe","ideviceenterrecovery.exe")}

def gui():
    from coach_ui import gui as show_v5
    show_v5()

if __name__=="__main__":
    if "--provider-proof" in sys.argv:
        out=Path(sys.argv[sys.argv.index("--provider-proof")+1])
        with out.open("x",encoding="utf-8") as stream:json.dump(bundled_provider_inventory(),stream)
    elif "--native-details-proof" in sys.argv:
        from coach_ui import native_details_proof
        native_details_proof(sys.argv[sys.argv.index("--native-details-proof")+1])
    elif "--native-shape-proof" in sys.argv:
        from coach_ui import native_shape_proof
        native_shape_proof(sys.argv[sys.argv.index("--native-shape-proof")+1])
    elif "--render-fixtures" in sys.argv:
        from coach_ui import fixture_frames
        fixture_frames(sys.argv[sys.argv.index("--render-fixtures")+1])
    elif "--observe-only" in sys.argv:
        try:
            rows=scan_windows()
            result_data=[]
            for x in rows:
                ev=model_details_for(x,more="--more" in sys.argv) if len(rows)==1 else None
                result_data.append({"mode":x.mode,"product":ev.product if ev else None,"ios_version":ev.version if ev else None,"hardware":ev.hardware if ev else None,"build":ev.build if ev else None})
            result=json.dumps(result_data)
            if sys.stdout is not None: print(result)
            elif getattr(sys,"frozen",False):
                out=Path(sys.executable).parent/"DFU-OBSERVATION.json"
                with out.open("x",encoding="utf-8") as stream:stream.write(result)
        except Exception:
            print("USB detection unavailable");sys.exit(2)
    else:gui()
