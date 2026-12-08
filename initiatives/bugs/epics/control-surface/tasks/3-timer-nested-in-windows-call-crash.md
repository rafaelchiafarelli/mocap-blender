## 3. Blender crashes in BLI_timer_execute when a device window is placed

- **Symptom:** Blender closes (access violation in `BLI_timer_execute`, no
  Python frame) right after a window of the add-on opens or moves: the 4-Mix
  menu window (deck B IN, Properties, Rafael 2026-12-06 in 0.1.78, adding
  objects to the scene); before, 0.1.65 on 2026-11-29 and 1 of 11 runs of
  `check_multi_device.py`.
- **Where:** every `bpy.app.timers` callback of the add-on that calls
  `oswindow.place` / `oswindow.focus` (`SetWindowPos` / `SetForegroundWindow`
  on Blender's own window). Windows delivers messages inside the call and
  Blender runs its timers again, inside the running one. The trace of
  2026-12-06 shows `menu_window._settle` entered inside its own
  `oswindow.place`; the inner run returned None, so Blender freed the timer
  the outer loop was still on.
- **How to reproduce:** rare; open and close the 4-Mix window (deck A/B IN)
  many times. Not reproduced on demand.
- **Impact:** Blender closes; unsaved work is lost (recovery file only).
- **Status:** Fixed (2026-12-06) — `fixes/0000fd/timer-reentry`:
  `oswindow.not_nested` wraps every add-on timer; inside a Windows call it
  does nothing and returns `NESTED_RETRY_S`, never None.
