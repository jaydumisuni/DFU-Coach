"""Stage only the five Apple identity and standard Recovery helpers and their transitive native DLLs.

Run in an isolated Windows CI runner, never on an owner's installed system.
Package/source notices are a separate publication gate.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import pefile

HELPERS = ("idevice_id.exe", "ideviceinfo.exe", "irecovery.exe", "idevicepair.exe", "ideviceenterrecovery.exe")

def stage(root, dest):
    root, dest = Path(root), Path(dest)
    source = root / "ucrt64" / "bin"
    dest.mkdir(parents=True, exist_ok=False)
    system = Path(os.environ["SystemRoot"]) / "System32"
    queue = list(HELPERS)
    copied = {}
    system_imports = set()
    while queue:
        name = queue.pop(0)
        if name.lower() in copied:
            continue
        if not name or Path(name).name != name or "/" in name or "\\" in name:
            raise ValueError("Invalid import basename")
        origin = source / name
        if not origin.is_file():
            if (system / name).is_file() or name.lower().startswith(("api-ms-win-", "ext-ms-win-")):
                system_imports.add(name)
                continue
            raise FileNotFoundError(name)
        if origin.suffix.lower() not in (".exe", ".dll"):
            raise ValueError("Unexpected provider file")
        pe = pefile.PE(str(origin), fast_load=True)
        try:
            if pe.FILE_HEADER.Machine != 0x8664:
                raise ValueError("Provider is not AMD64")
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                                    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
            deps = {entry.dll.decode("ascii") for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT")
                    for entry in getattr(pe, attr, ())}
        finally:
            pe.close()
        target = dest / name
        shutil.copyfile(origin, target)
        copied[name.lower()] = {"name": name, "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                               "bytes": target.stat().st_size, "imports": sorted(deps)}
        queue.extend(sorted(deps))
    if not all(name.lower() in copied for name in HELPERS):
        raise ValueError("Missing identity helper")
    # No device access in this mechanical smoke test. Strip other toolchain PATH.
    env = dict(os.environ)
    env["PATH"] = str(system) + os.pathsep + str(system.parent)
    for name in HELPERS:
        completed = subprocess.run([str((dest/name).resolve()), "--help"], capture_output=True, text=True,
                                   cwd=dest, env=env, timeout=15)
        output = completed.stdout + completed.stderr
        if completed.returncode not in (0, 1) or not output.strip():
            raise RuntimeError(f"{name}: cannot start with isolated DLL closure ({completed.returncode})")
    report = {"files": list(copied.values()), "system_imports": sorted(system_imports),
              "help_smoke": list(HELPERS), "scope": "mechanical provider only; no attached phone"}
    (dest.parent / "provider-custody.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: stage_apple_provider.py MSYS2_ROOT DEST")
    stage(sys.argv[1], sys.argv[2])
