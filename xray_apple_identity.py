"""X-Ray Apple transport's narrow, non-pairing ProductType projection.

This adapter keeps the read-only mode-specific identity query and omits pairing, personal identifier output and device writes.
"""
from pathlib import Path
import re
PRODUCT=re.compile(r"(?:iPhone|iPad|iPod)\d+,\d+")
def query_product(mode,root,run,exists=lambda p:p.is_file()):
    root=Path(root)
    if mode=="Normal":
        listing,info=root/"idevice_id.exe",root/"ideviceinfo.exe"
        if not (exists(listing) and exists(info)):return None
        ids=[v.strip() for v in run([str(listing),"-l"],5).splitlines() if v.strip()]
        if len(ids)!=1 or not re.fullmatch(r"[A-Za-z0-9-]{1,128}",ids[0]):return None
        value=run([str(info),"-s","-u",ids[0],"-k","ProductType"],6).strip()
        return value if PRODUCT.fullmatch(value) else None
    if mode not in ("Recovery","DFU"):return None
    recovery=root/"irecovery.exe"
    if not exists(recovery):return None
    data={}
    for line in run([str(recovery),"-q"],6).splitlines():
        key,sep,value=line.partition(":")
        if sep and key.strip().upper() in ("MODE","PRODUCT","PRODUCTTYPE"):
            k=key.strip().upper()
            if k in data:return None
            data[k]=value.strip()
    if data.get("MODE","").lower()!=mode.lower():return None
    value=data.get("PRODUCT") or data.get("PRODUCTTYPE") or ""
    return value if PRODUCT.fullmatch(value) else None

from dataclasses import dataclass
VERSION=re.compile(r"\d{1,2}\.\d{1,2}(?:\.\d{1,2})?")
@dataclass(frozen=True)
class ProductEvidence:
    product:str|None
    version:str|None=None
    continuity:int|None=None
    hardware:str|None=None
    build:str|None=None
    status:str|None=None

def _version(v):
    v=v.strip()
    return v if VERSION.fullmatch(v) else None
def _chip(v):
    # Product continuity only; never printed, persisted or exported.
    v=v.strip()
    if not re.fullmatch(r"(?:0[xX][0-9a-fA-F]+|[0-9]+)",v):return None
    try:
        n=int(v,16 if v.lower().startswith("0x") else 10)
        return n if 0<n<2**64 else None
    except ValueError:return None

def query_product_details(mode,root,run,exists=lambda p:p.is_file(),more=False):
    root=Path(root)
    def safe(args,timeout):
        try:return run(args,timeout).strip()
        except (OSError,RuntimeError,__import__('subprocess').SubprocessError):return ""
    if mode=="Normal":
        listing,info=root/"idevice_id.exe",root/"ideviceinfo.exe"
        if not (exists(listing) and exists(info)):return ProductEvidence(None)
        ids=[v.strip() for v in safe([str(listing),"-l"],5).splitlines() if v.strip()]
        if len(ids)!=1 or not re.fullmatch(r"[A-Za-z0-9-]{1,128}",ids[0]):return ProductEvidence(None)
        def key(k):return safe([str(info),"-s","-u",ids[0],"-k",k],6)
        product=key("ProductType")
        if not PRODUCT.fullmatch(product):return ProductEvidence(None)
        version=_version(key("ProductVersion"))
        # This optional non-pairing read enables in-memory correlation after
        # mode changes; no identifier leaves the session through UI/log/JSON.
        continuity=_chip(key("UniqueChipID")) if version else None
        hardware=key("HardwareModel") if more else ""
        build=key("BuildVersion") if more else ""
        return ProductEvidence(product,version,continuity,hardware if re.fullmatch(r"[A-Za-z0-9]{2,20}",hardware) else None,build if re.fullmatch(r"[0-9]{2}[A-Z][0-9A-Za-z]{1,8}",build) else None)
    if mode not in ("Recovery","DFU"):return ProductEvidence(None)
    recovery=root/"irecovery.exe"
    if not exists(recovery):return ProductEvidence(None)
    data={}
    for line in safe([str(recovery),"-q"],6).splitlines():
        k,sep,v=line.partition(":");k=k.strip().upper()
        if sep and k in ("MODE","PRODUCT","PRODUCTTYPE","PRODUCTVERSION","ECID","MODEL","BUILDVERSION"):
            if k in data:return ProductEvidence(None)
            data[k]=v.strip()
    if data.get("MODE","").lower()!=mode.lower():return ProductEvidence(None)
    product=data.get("PRODUCT") or data.get("PRODUCTTYPE") or ""
    if not PRODUCT.fullmatch(product):return ProductEvidence(None)
    hardware=data.get("MODEL","");build=data.get("BUILDVERSION","")
    return ProductEvidence(product,_version(data.get("PRODUCTVERSION","")),_chip(data.get("ECID","")),hardware if re.fullmatch(r"[A-Za-z0-9]{2,20}",hardware) else None,build if re.fullmatch(r"[0-9]{2}[A-Z][0-9A-Za-z]{1,8}",build) else None)
