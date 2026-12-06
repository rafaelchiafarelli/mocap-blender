## 2. Deck D = the cutting desk

- **Status:** planned (2026-12-06).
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
