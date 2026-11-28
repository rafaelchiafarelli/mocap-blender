## 56. SYNC records, OUT leaves at the recorded position; relative 90°; the 3D cursor moves like an object

- **Depends on:** task 55 (replaces its SYNC = confirm).
- **Contract:**
  - In: Rafael (2026-11-28): task 55's SYNC made no sense. SYNC becomes
    "record the situation", OUT "leave and abandon", blinking while the tool
    is on; for move, scale and rotate (object and 3D cursor) SYNC records the
    current position, OUT leaves at the last recorded one. The 90° mode
    turns from where the rotation started (or the last SYNC), not to an
    absolute multiple of 90°: IN, 2, 2 with nothing else leaves the object
    where it was; a free turn on 2 and then 2 goes back to the start and
    counts 90° from there. Answers to the questions of the same day: the
    operation goes on after SYNC; only SYNC/OUT end it (the same number
    again no longer confirms; click/Enter = SYNC, right click/Esc = OUT);
    the 90° base is the last recorded position; deck A's 1–4 behave like
    deck C's.
  - Delivers:
    - `grab.py`: a recorded state (`_snapshot` / `_restore`) taken at the
      start; `request("save")` records the current state and goes on from
      there (`_rebase`); `request("abandon")` puts the recorded state back
      and ends; left click/Enter = save, right click/Esc = abandon; the 90°
      mode starts at 0° from the base (start or last save), the axis change
      of a rotation goes back to the recorded state, `rotate_snap_off`
      (the number's 3rd press) leaves the 90° mode where it is; a
      `CURSOR` target (`control_surface.grab_cursor`): MOVE of
      `scene.cursor.location`, with the mouse, the platter, grid and
      geometry snapping; `state()` gives the target.
    - `blender_glue.py`: states `grabbing` / `grab_axis` for the selection
      only, `cursor_grabbing`, `tool_on` (a selection grab running or
      SCALE/ROTATE armed), `cursor_axis` = the cursor grab's axis;
      actions `grab_save`, `tool_out`, `rotate_snap_off`,
      `cursor_grab_start`, `cursor_save`, `cursor_out`; the vertex pick
      records its start (SYNC records, OUT puts it back, CUP no longer ends
      it); deck A's CUP/CUE/PLAY and IN end a cursor grab where it is.
    - Mapping: deck C SYNC with `grabbing` → `grab_save`, OUT L/C with
      `tool_on` → `tool_out` (blinking); numbers: rotation 2nd press 90° on,
      3rd off, move/scale nothing; deck A 1–4 → `cursor_grab_start`
      FREE/X/Y/Z, during the grab another number → `grab_axis`, the same
      nothing, the platter → `grab_push`; SYNC L/A with `cursor_moving` →
      `cursor_save`, OUT L/A with `cursor_moving` → `cursor_out`
      (blinking); 1 L/A lit while the free cursor grab runs.
    - Version 0.1.60; README, CLAUDE.md, `acoes-4mix.md`, docs.
- **Pre-work:** none.
- **Out of scope:** switching tools (RE/IN/1–4 of the other target, delete)
  still confirms a running grab where it is; the Extrude grab (CUP, Edit
  Mode) still ends with CUP again; Inset/Bevel/Loop Cut unchanged; SYNC
  without a grab (deck C view, deck A Cursor to Selected) unchanged.
- **Tests:** pytest 175 + 1 skipped (bundled tests rewritten for SYNC/OUT,
  the relative 90° mode and deck A's cursor grab); windowed
  `check_sync_saves_out_abandons.py` (replaces `check_sync_confirms.py`):
  IN 2 2 → 0°, quarter → 90°; 7°, 2 → 0°, quarter → 90°; SYNC at 7°, +5,
  OUT → 7°, tool off; SYNC at 7°, 2, quarter → 97°; scale and move back to
  the record; deck A grab and vertex pick SYNC/OUT; `check_grid_s2_vol.py`,
  `check_delete_and_vertex_pick.py`, `check_cursor_to_mouse.py` updated and
  passing; validation round `check_all_bindings.py` 137/137 OK.
- **Found while testing:** subclassing the registered grab operator broke
  Blender's class lookup ("unable to get Python class for RNA struct"), so
  both operators share a mixin; a SYNC arriving in the same tick as platter
  pushes recorded them too, so the save is handled first in the tick.
