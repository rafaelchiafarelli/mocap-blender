## 5. SMC-PAD window

- **Status:** done in code (2026-12-06, add-on 0.1.75); windowed look left for the end of the epic. The knob labels wait for multi-device task 18 (they show as free).
- **Depends on:** multi-device tasks 7 (pads) and 13 (generated windows);
  the knob labels need task 18.
- **Contract:**
  - In: `../design-2026-12-06.md` §4, mockup "SMC-PAD" in the canvas.
  - Delivers a `layout` in `devices/m_vave_smc_pad.json` (contract change of
    that profile, same shape as the 4-Mix's) and the window drawn from it:
    the 16 pads of the current preset / bank with the colours the add-on
    writes (type, target / selected / stored, keyframe, object gone, empty),
    the bank's role, the target, the 8 knob labels of the current knob bank
    (bank 2 follows the target's type), the five buttons. Display only.
- **Tests:** pytest: layout built from the profile, a pad's look equals the
  colour sent to the device; windowed check.
- **As built:** `layout` in `devices/m_vave_smc_pad.json` (Pads 4 × 4 with
  `"pads": true`, Knobs beside, Buttons); `surface_view.apply_pads` (pure)
  and, in `surface_windows.py`, `_pad_of` / `_pad_status` and pad cells
  painted in their RGB. No new drawing path: the generic device window.
- **Open (Rafael):** the pads' order on the device (the window puts PAD 1–4
  on top).

