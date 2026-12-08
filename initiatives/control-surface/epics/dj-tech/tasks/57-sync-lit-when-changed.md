## 57. SYNC lit only when there is something to record; it blinks 3 times when it records

- **Status:** postponed (Rafael, 2026-11-29: "cancele o teste da tarefa 57 e
  vamos shiftar ela para depois"). The code is in 0.1.61 and later (commit
  768d954) and installed; its windowed check and the validation round were
  not run and are cancelled for now. It comes back after the multi-device
  spike; until then it is not done, and nothing built on it counts on it.
- **Depends on:** task 56.
- **Contract:**
  - In: Rafael (2026-11-28): when SYNC records, make it blink 3 times and
    then go back to its state; light SYNC only once the object was changed
    (by the mouse or the platter), which makes more sense.
  - Delivers:
    - `engine.py`: a binding's optional `flash_blink: [on_ms, off_ms]`
      (needs `flash_ms`): the flash blinks instead of staying lit;
      validated.
    - `grab.py`: `changed()` — the running grab is away from its record
      (its offset — move, scale factor, angle — was non-zero since the last
      SYNC; back to the record on a rotation's axis change or the 90° mode
      entry counts as unchanged only until it moves again).
    - `blender_glue.py`: states `grab_changed` (selection grab changed) and
      `cursor_changed` (cursor grab changed, or the vertex pick away from
      its record).
    - Mapping: SYNC L/C lit on `grab_changed` (was `grabbing`), SYNC L/A on
      `cursor_changed` (was `cursor_moving`); `grab_save` / `cursor_save`
      bindings with `flash_ms` 900 + `flash_blink` [150, 150].
    - Version 0.1.61; README, CLAUDE.md, `acoes-4mix.md`, docs.
- **Pre-work:** none.
- **Out of scope:** OUT's LED (still blinks while the tool is on); SYNC's
  other flashes and the view SYNC.
- **Tests:** pytest (flash_blink validation and look, the SYNC LED on the
  changed states); windowed `check_sync_saves_out_abandons.py` extended with
  the changed states.
