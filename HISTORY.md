# V18.3: standard mode controls

- Added model-aware Exit Recovery and Exit DFU instructions with fresh Normal USB confirmation.
- Added an explicitly confirmed standard Recovery request for one already-paired normal-mode device; physical-button fallback remains available. No restore, erase, new pairing or boot-environment write is performed.
- Fixture results do not constitute physical device qualification.

# Development history

Reconstructed on 2026-12-30. Early design iterations are actual design previews, not fabricated source releases. Public copies omit private local paths, provider binaries, hardware identifiers, logs and private project references. Earlier normal-mode lookups were normalized to non-pairing mode. Historical snapshots are not supported current builds.

## V1: standalone DFU coaching prototype

Initial Tkinter coach, USB-mode classification, model grouping and two-observation DFU confirmation. The preserved original source is the starting point.

Reconstruction fixture verification: 8 tests passed.

## Design: initial glass interface

Compact branded glass window and timer/step layout. Preview(s): [glass-first.jpg](docs/design/glass-first.jpg). These are resized copies of the original design renders, not live hardware screenshots.

## V2: phone-first visual direction

Phone illustration, connection/discovery concept and animated-loading exploration. Preview(s): [v2-phone-first.jpg](docs/design/v2-phone-first.jpg), [v2-loading.jpg](docs/design/v2-loading.jpg). These are resized copies of the original design renders, not live hardware screenshots.

## V3: depth and button visualization

Perspective phone rendering and more visible press/hold guidance. Preview(s): [v3-depth.jpg](docs/design/v3-depth.jpg). These are resized copies of the original design renders, not live hardware screenshots.

## V4: crystal phone design

Refined device illustration and polished lighting direction. Preview(s): [v4-crystal.jpg](docs/design/v4-crystal.jpg). These are resized copies of the original design renders, not live hardware screenshots.

## V5: implement the approved device-state interface

Separated the coach state, UI renderer and device discovery. Phone appears only after identification.

Reconstruction fixture verification: 23 tests passed.

## V6: automatic model identification

Read-only Apple model projection and automatic family selection.

Reconstruction fixture verification: 28 tests passed.

## V7: center the native coach window

Center the compact desktop window using the primary work area.

Reconstruction fixture verification: 31 tests passed.

## V8: begin timed guidance on Start

Remove the extra readiness click for timed hold sequences.

Reconstruction fixture verification: 33 tests passed.

## V9: visualize press, hold and release

Add semantic button actions and clarify release guidance.

Reconstruction fixture verification: 37 tests passed.

## V10: update the standalone app icon

Introduce the revised app icon and preserve the coach layout.

Reconstruction fixture verification: 37 tests passed.

## V11: polish glass and device-version reporting

Refine the glass surfaces and controls, report actual OS version only when exposed.

Reconstruction fixture verification: 44 tests passed.

## V12: retain guidance across USB transitions

Transparent icon and continuous phone illustration during expected device re-enumeration.

Reconstruction fixture verification: 47 tests passed.

## V13: device information panel and gesture assets

Add a details panel and device-reported board/build fields alongside visual finger guidance.

Reconstruction fixture verification: 52 tests passed.

## V14: animate white ghost fingers

Replace the gesture asset and animate contact, lift and held-button indication.

Reconstruction fixture verification: 52 tests passed.

## V15: automatic timing for all supported iPhone families

Five-second preparation, automatic steps, bounded USB transition observation and moving ring.

Reconstruction fixture verification: 58 tests passed.

## V16: faster native detection and in-window details

Present USB device enumeration, separate metadata worker, stronger animated ring and direct in-window modal.

Reconstruction fixture verification: 61 tests passed.

## V17: on-phone countdown and taskbar entry

Render the five preparation numbers on the phone screen and correct native taskbar eligibility while retaining clipped corners.

Reconstruction fixture verification: 64 tests passed.

## Document public setup, verification limits and development provenance

Add portable setup/build guidance, current preview and provenance for historical design renders.

## V18: separate DFU and Recovery guides

Added sibling DFU and Recovery controls, model-specific physical power-off/cable-reconnect guidance, retention across an expected USB absence, and fresh USB-based confirmation. No device command is sent. 76 fixture tests passed on both machines; 39 native-rendered screens were verified. Physical Recovery test remains outstanding.
