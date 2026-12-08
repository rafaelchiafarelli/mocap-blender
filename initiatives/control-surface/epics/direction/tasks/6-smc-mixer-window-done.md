## 6. SMC-Mixer window

- **Status:** done in code (2026-12-06, add-on 0.1.76); windowed look left for the end of the epic.
- **Depends on:** multi-device tasks 5 (profile, done) and 13; shows real
  channels once task 9 (channel engine) exists, until then the mapping's
  labels.
- **Contract:**
  - In: `../design-2026-12-06.md` §4, mockup "SMC-Mixer" in the canvas.
  - Delivers a `layout` in `devices/m_vave_smc_mixer.json` and the window:
    header (pinned character, region, layout, follow selection), 8 channels
    (shape, the 4 keys □ R S M in the device's colours, fader value and the
    pickup mark), the 11 bottom keys. Display only.
- **Open (Rafael):** which physical bottom key gets each global key
  (multi-device task 12; the mockup is a proposal).
- **Tests:** pytest: layout from the profile; windowed check.
- **As built:** `layout` in `devices/m_vave_smc_mixer.json` (one column per
  channel: KNOB, SQUARE, R, S, M, FADER × 8; the bottom row in Rafael's
  order) and a mapping with no bindings, `mappings/m_vave_smc_mixer.json`,
  added to `blender_glue.MAPPINGS`, so the device connects and its generic
  window opens. Everything shows as free until multi-device tasks 8–12; the
  mockup's header (character, region, layout), key colours and pickup mark
  come with the channel engine (task 9), since they need its state.

