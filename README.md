# DFU Coach

**THE TECH GUY DS** · Standalone Windows guide for entering Apple device DFU mode using the device's physical buttons.

![DFU Coach preview](docs/current-preview.png)

## What it does

- Identifies supported connected iPhones and their USB mode.
- Provides a five-second preparation countdown directly on the phone illustration, then automatically guides timed button actions.
- Retains instructions through expected USB transitions and confirms DFU only after fresh matching USB observations.
- Provides an animated ring, press/hold/release cues and an in-window device information panel.
- Reads available model, mode, board, build and iOS version through local, read-only interfaces. Unknown values remain explicitly unavailable.

DFU Coach does not jailbreak, unlock, flash, restore or erase devices. It does not bypass access controls. Physical button operations are performed by the user.

## Run from source (Windows)

Python 3.10+ with Tkinter and Pillow is required. From the repository directory:

```powershell
python -m pip install -r requirements.txt
python dfu_coach.py
```

For model identification, obtain legitimate compatible Windows builds of the [libimobiledevice](https://github.com/libimobiledevice/libimobiledevice) and [libirecovery](https://github.com/libimobiledevice/libirecovery) utilities from their respective maintainers. Put the required executables and their matching dependencies in an `apple` directory beside the app, or set `DFU_COACH_APPLE_TOOLS` to their installed directory. V18/V18.1 did not distribute these helpers. The V18.2 portable candidate is designed to bundle an officially sourced helper/DLL set with separate corresponding-source and license notices. Source builds still use the explicit directory configuration above. Apple's normal Windows device-driver support may be required. Unknown or ambiguously connected devices do not get an unverified button sequence.

## Tests

```powershell
python -m unittest discover -v
```

To build a local Windows executable, install PyInstaller and run:

```powershell
python -m pip install PyInstaller
python -m PyInstaller --onefile --windowed --name "DFU Coach" --add-data "assets;assets" --icon "assets/dfu-icon.ico" dfu_coach.py
```

## Current state

V18 is the current development snapshot. It adds separate DFU and Recovery guidance buttons and a physical Recovery shortcut that keeps instructions visible across the expected USB disconnect. Recovery is confirmed only by two fresh matching USB observations. The local qualification passed 76 fixture tests on Linux and Windows and 39 native-rendered screens, including taskbar style verification. The older iPhone SE was physically observed entering DFU; modern iPhone DFU and the new Recovery shortcut still need physical qualification. The [V17 public preview](https://github.com/jaydumisuni/DFU-Coach/releases/tag/v17) remains available. Exact installed iOS version in Recovery and DFU is not yet independently established where the documented read-only interface does not provide it. A version last verified in normal mode may be shown with its source when device continuity is established.

## History

See [HISTORY.md](HISTORY.md) for the actual preserved source snapshots and design evolution. Git history was reconstructed from stored development artifacts on 2026-12-30; the commit timestamps are reconstruction timestamps. Historical snapshots are not the supported current version. The published source replaces private workstation-specific tool locations with a portable configuration and normalizes early identity queries to non-pairing mode.

Third-party dependencies retain their own licenses. No license grant for the project's source or branding is implied merely by public repository access.

## Recovery and DFU exit

A supported normal-mode device offers Recovery entry using either the physical-button guide or, after explicit confirmation, the standard Recovery request on an already-paired USB device. Exit Recovery and Exit DFU offer the physical restart sequences for the identified device family. The app confirms the destination USB mode with fresh observations rather than treating a command or countdown as completion. No restore or erase is included.
