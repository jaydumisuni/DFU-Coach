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
