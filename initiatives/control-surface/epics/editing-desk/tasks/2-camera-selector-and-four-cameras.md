## 2. D FILTER selects the camera; 1–4 are four cameras

- **Status:** planned (2026-12-07).
- **Depends on:** epic direction tasks 1–3 (`cutting.py`, `shots.py`).
- **Contract:**
  - In: design §4 and §4.1 (Rafael: D FILTER is a camera selector; four
    numeric keys, four cameras; choosing the camera in Blender's panel is
    odd).
  - Delivers on deck D:
    - D FILTER (after the centre tap, as C FILTER) turns through the scene's
      cameras in Outliner order; the one shown becomes the **camera in
      preparation** (replaces Pin selection; the SMC-PAD pin keeps working);
    - 1–4 = camera slots: press cuts to that slot's camera at the playhead
      (as 3 did); SHIFT + 1–4 stores the camera in preparation in the slot;
      LED lit = the slot's camera is on air; slots default to the first four
      cameras by name; stored in the scene (custom properties);
    - previous / next shot stay on SHIFT + platter; the cut delete moves to
      SHIFT + OUT, twice (open: design §8);
    - windows and status: the slots' camera names on the 1–4 cells,
      "preparing" follows D FILTER.
  - Updates `acoes-4mix.md` deck D table.
- **Open:** design §8.2 (press = cut, or prepare only).
- **Tests:** pytest (slots, defaults, filter → camera index, pure); the
  direction smoke test extended; validation round recipes.
