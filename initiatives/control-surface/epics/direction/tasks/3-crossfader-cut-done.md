## 3. Crossfader cut and the camera in preparation

- **Status:** done in code (2026-12-06, add-on 0.1.73); hardware run with the rest of the epic.
- **Depends on:** task 1; multi-device tasks 6 (pins) and 7 (SMC-PAD target).
- **Contract:**
  - In: `../design-2026-12-06.md` §3: the camera in preparation is the
    SMC-PAD's target when it is a camera, read from Blender's pins, not from
    the other device (decision D3 holds).
  - Delivers: `preview_camera(scene)` (the pinned SMC-PAD target if it is one
    camera, else none) and the `CROSSFADER` binding (CC 0x19, absolute): a
    cut happens when the fader crosses the middle (with hysteresis, so the
    jitter seen on CUE MIX does not cut twice); the cut = `cut_here` with the
    camera in preparation, which is then on air (it stays the SMC-PAD target
    until another camera is tapped). Without a
    camera in preparation: no cut, the panel says why. The crossfader's
    position is unknown until it moves (no snapshot, test of 2026-11-20).
  - Docs: `acoes-4mix.md`, `acoes-smc-pad.md` (bank 2's tap now also feeds the
    cut), version bump.
- **Tests:** pytest: crossing detection with hysteresis and jitter, no camera
  → no cut, the cut uses the pinned camera. Hardware: Rafael's run.
- **As built:** `shots.Crossfade` (dead band 54–74), `cutting.crossfade`
  (`preview_camera` itself came with task 1), binding `CROSSFADER` `value` →
  `crossfade` in `mappings/blender_modes.json`. A cut to the camera already on
  air is refused with a message, as is a cut without a camera in
  preparation. Tests: `tests/test_shots.py`, `tests/test_engine.py`, the
  direction smoke test.

