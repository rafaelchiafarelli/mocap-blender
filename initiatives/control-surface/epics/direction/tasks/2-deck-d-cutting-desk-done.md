## 2. Deck D = the cutting desk

- **Status:** done in code (2026-12-06, add-on 0.1.72); hardware run with the rest of the epic.
- **Depends on:** task 1. Replaces dj-tech task 60 on deck D.
- **Contract:**
  - In: `../design-2026-12-06.md` §3 (decided by Rafael 2026-12-06).
  - Delivers deck D's bindings in `mappings/blender_modes.json`, Object and
    Edit Mode alike: right platter = frame by frame, SHIFT + platter = shot by
    shot; PLAY/PAUSE = play / pause (lit while playing); CUE = shot start;
    IN / OUT = shot start / end here; RE = shot loop (blinks while on);
    1 / 2 = previous / next shot; 3 = cut here to the camera in preparation
    (task 3's rule; nothing without one); 4 = delete the cut (two presses,
    armed like OUT, 5 s). Deck D's OUT leaves the "OUT arms delete on every
    deck" rule (dj-tech task 48); A, B and C keep it. SYNC and CUP stay free.
  - Docs: `acoes-4mix.md` (deck D table, rule 32 updated), README, version
    bump; copy of `acoes-4mix.md` to the review folder.
- **Tests:** pytest per binding (mapping validates, deck D layer decodes, OUT
  on D does not arm delete); windowed check of play, loop and cut.
  Hardware: Rafael's run.
- **As built:** bindings and indicators at the end of
  `mappings/blender_modes.json`; LEDs: PLAY/PAUSE lit while playing, CUE lit on
  a shot's first frame (`at_shot_start`), RE blinks with the loop, 3 lit while
  there is a camera in preparation (`preview_ready`), 4 blinks armed; IN / OUT
  / 3 flash 1 s, 4's delete 2 s. The `playing` state now finds the 3D View's
  screen when the timer has none (`blender_glue._playing`). Deck D's OUT
  disarms the selection delete like any other key. Tests in
  `tests/test_engine.py` (deck D section).

