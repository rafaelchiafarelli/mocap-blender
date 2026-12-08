# control_surface — testing

Three levels, from cheapest to the hardware.

## 1. pytest (every commit)

From the `mocap-blender` root: `pytest -q` collects `tests/` (the `mocap_blender` package, which runs the pinned Blender) and `control_surface/tests/` (`pyproject.toml` `testpaths`): 378 passed on 2026-12-07 after the merge into `dev`, ~80 s; `pytest -q control_surface/tests` alone, 354 in ~15 s.

| File | What |
|---|---|
| `tests/test_profile.py` | decoding of every control type, LEDs, layers |
| `tests/test_leds.py` | LedDriver: on/blink, only changes sent, resend, forget |
| `tests/test_engine.py` | the mapping format and validation; the bundled mapping control by control with a `FakeBlender` (states, actions, operator calls) and the LED values sent; intro, flash, toggles, centre tap, ownership |
| `tests/test_layers.py` | deck and SHIFT layers |
| `tests/test_knob_select.py` | the C FILTER object choice |
| `tests/test_oswindow.py` | `outside_click` and the no-ops off Windows |
| `tests/test_oswindow_nested.py` | fix 0000fd: a timer entered inside a Windows call skips and asks to run again (never None) |
| `tests/test_grid_sizes.py` | the S2 VOL grid size choice: ends, every size reachable, hysteresis, labels |
| `tests/test_tour.py` | the vertex walk of the deck A vertex pick (needs numpy: skipped in WSL, the same checks run in the smoke test) |
| `tests/test_shots.py` | shots from camera markers: order, edges, steps, start / end here, loop range, platter pulses, crossfader crossing (epic direction, tasks 1, 3) |
| `tests/test_monitor_view.py` | the cut monitor's strip, camera line, thirds and camera frame (epic direction, task 4) |
| `tests/test_blender_smoke.py` | runs `tests/blender_smoke.py` inside the pinned Blender 5.2.2 (`-b`, skipped if G: is not mounted): registers the add-on, round trip with fake ports, unregister releases the ports, WinMM port listing; and `tests/blender_smoke_direction.py`: the cutting desk on a scene with three cameras (epic direction) |

A new binding or indicator gets a test in `test_engine.py` that presses the
real bytes (from `devices/dj_tech_4mix.json`) through `make_bundled()` and
checks `fb.actions` / `fb.calls` and `led_values(sent, addr)`. New action or
state names must also go into `BUNDLED_ACTIONS` / `BUNDLED_STATES`.

## 2. Windowed checks (behaviour that needs Blender's UI)

Operators that need a window (view, grab, menus, the 4-Mix window, the mouse)
cannot run in `blender -b`. `tests/windowed/check_*.py` start Blender with a
window, drive the add-on from a timer, write a JSON result and quit. Some use
the **real mouse** (`SetCursorPos`, `mouse_event`) and need the PC left alone
for ~20 s.

```bash
cd control_surface/tests/windowed
./run.sh                      # all
./run.sh check_snapping.py    # one
```

| Check | Verifies |
|---|---|
| `check_menu_window.py` | the 4-Mix window opens with the menu, resizes per level, row clicks, closes; screenshots |
| `check_click_outside.py` | hover keeps it open, click inside keeps it, quick and normal clicks outside close it |
| `check_other_program_in_front.py` | with Notepad in front: the window shows on top and stays; a click on Notepad closes it |
| `check_cursor_to_mouse.py` | 3D cursor to the mouse (surface / empty space); the action is unbound since task 56 |
| `check_snap_menu.py` | the eight Shift+S operators |
| `check_snapping.py` | snap cycle; grid move and scale; geometry move onto a vertex; cursor onto a vertex |
| `check_snapping_edit_mode.py` | geometry snapping of a vertex in Edit Mode |
| `check_snap_sweep.py` | geometry snapping while the mouse sweeps a plane and another cube: rests on the plane, grabs vertex/edge, no corner swapping; marker screenshots |
| `check_grid_s2_vol.py` | S2 VOL values → every 3D View's grid scale; jitter at a boundary keeps it; the grid move lands on it (real mouse); the deck A cursor grab (task 56) lands on a 50 cm grid after 30 × 1 cm pushes, OUT puts it back, free without snapping; screenshot with the note |
| `check_add_config.py` | a 2nd add after the 1st was changed opens with its own values and stays where it was added after a change (0.1.57); task 52: after an add like Shift+A (its panel laid out), deck A's add is Blender's last operator and that panel reads its name; the settings level opens; IN/platter/IN rebuilds the cylinder (not a duplicate) and the registered operator gets the value; a field set directly rebuilds; OUT closes; Edit Mode add + resize; a real Ctrl+Z with the settings open ends them cleanly |
| `check_add_from_menu.py` | the real deck A path: IN opens the Add menu (4-Mix window), Mesh › Circle / Cube / Circle picked with IN (the window closes, the object is added, its settings open); crashed in 0.1.54 |
| `check_all_bindings.py` | validation round: every binding (see above) |
| `check_all_add_items.py` | validation round: every Add menu item (see above) |
| `check_sync_saves_out_abandons.py` | task 56 (replaces task 55's `check_sync_confirms.py`), platter only: IN 2 2 leaves the cube at 0°, a quarter turn → 90°; a 7° turn then 2 → back to 0°, quarter → 90°; SYNC at 7°, +5°, OUT → 7° and the tool off; SYNC at 7°, 2, quarter → 97°; scale and move back to the record on OUT; the same number in a move keeps it running; deck A: axis X grab, SYNC, OUT → the recorded cursor; 1 = FREE; vertex pick SYNC / OUT; task 57: every line also logs `grab_changed` / `cursor_changed` (SYNC lit) |
| `check_cut_monitor.py` | epic direction, task 4: the cut monitor opens split in two camera views and a strip, each view locked to its camera (on air / in preparation), both follow a cut and a new target, the loop shows, it closes; screenshots |
| `check_delete_and_vertex_pick.py` | task 54: deck A's IN ends the cursor grab and the vertex pick, 3 does nothing with the Add menu open; through a Session with fake ports: delete expires after 5 s, another key disarms, arm on A / delete on D; CUP vertex pick walks the cube's corners; task 51: the second CUP counts only while CUP is lit (Object Mode), deck A CUP/CUE/PLAY/SHIFT+CUP end the cursor grab, SYNC keeps it; task 56: CUP during the pick does nothing, OUT puts the cursor back where the pick started |

**Validation round** (task 53) — run it before handing a version over:

```bash
CHECK_TIMEOUT=600 ./run.sh check_all_bindings.py    # ~4 min: every binding of the mapping
CHECK_TIMEOUT=900 ./run.sh check_all_add_items.py   # ~4 min: every Add menu item, Object + Edit Mode
```

- `check_all_bindings.py`: for each of the mapping's bindings, resets the
  scene and the tools, reaches its `when` the way a person would (recipes:
  controller presses, the API only for Edit Mode and views), checks the
  states hold, sends the control's bytes and records which binding fired
  and `last_error`. Result `all_bindings.md`: OK / error / not reached /
  another binding fired / nothing fired. A new `when` state needs a recipe
  in `RECIPES` (and its place in `ORDER`). The cutting desk (epic direction):
  every reset clears the markers, the SMC-PAD's pin and the shot loop, and
  for deck D and the crossfader `_cut_scene` makes one shot of the scene
  camera from frame 1, pinned as the camera in preparation, at frame 20, so
  each command does its work instead of refusing (150 of 150 OK, 2026-12-06).
- `check_all_add_items.py`: every Add menu item through the real deck A
  path (the 4-Mix window closes as the item is added), its settings opened,
  the settings checked against the values the object was built with, the
  first number changed (the object rebuilt), OUT. Items with "…" are
  skipped (dialogs, file browsers). Result `all_add_items.md`.
- Both write a `*.progress.json` after every step, so a crash shows where.
- `check_all_bindings.py` nudges the mouse 1 px over the 3D View at every
  reset: a resting mouse left Blender's last known position stale after a
  4-Mix window opened and closed, and deck A's 1 once found no 3D View
  under it (2026-11-24; a hand on the mouse keeps it fresh).
- 2026-11-28, 0.1.60: 137/137 bindings OK. 2026-11-24, 0.1.59: 131/131 bindings OK. 2026-11-23: 129/129 bindings OK; 80 items OK + 4 skipped (the first run
  found Quick Fur failing on redo, fixed in 0.1.56; two items once reported
  "menu closed early" and did not repeat). 2026-11-24, 0.1.57: 80 OK, the
  settings matching the built object in all 80 (they showed the last add's
  values before).

They are not collected by pytest (named `check_*`). `run.sh` deletes the
4-Mix window position they leave in the portable Blender's config.

Multi-device (2026-11-29): `check_multi_device.py` — the 4-Mix and the
Arduino at once (fake ports): BTN 2 Undo / held Redo through Blender's undo,
Local View and Keyframe on the pinned cube with another object selected
(selection unchanged), ENC 1/2/3, both device windows (size from the layout,
on top; the 4-Mix window following deck C and Edit Mode), the overlay, a
disconnect closing its window; screenshots. Passed on 2026-11-29 after the
Local View fix. The validation round takes another mapping:
`CHECK_MAPPING=arduino_micro CHECK_TIMEOUT=600 ./run.sh check_all_bindings.py`
Run on 2026-11-29 in the opensew Blender (0.1.65 code + trace):
`blender_modes` 137/137 OK, `arduino_micro` 13/13 OK; `check_multi_device.py`
passed 10 of 11 runs (one crash in `BLI_timer_execute`, see `CLAUDE.md`
gotchas; its cause found and fixed on 2026-12-06, fix 0000fd); the smoke test passed. The opensew Blender is picked with
`CONTROL_SURFACE_BLENDER=…/5.2.2-opensew/blender-5.2.2-windows-x64/blender.exe`.

## 3. Hardware

- `tools/probe_echo.py`: echoes every message back and logs it (LED checks);
  `[seconds] [port] [--no-echo]` pick another device and only log (the
  Arduino Micro was probed with `1200 "Arduino Micro" --no-echo`,
  2026-11-29).
- `tools/probe_sysex.py`: sends one SysEx message and logs the answer.
- **The debug log** (see [`usage.md`](usage.md#debugging-a-problem)) is the
  record of a hardware session: every message in and out with its decoded
  control, and every tool-state change.

## 4. Open test list (2026-11-22)

Not yet seen on the hardware, or not covered by an automatic check:

**The 4-Mix window (tasks 42)**
1. Opening from the controller with Blender focused, the mouse over the
   viewport: it stays open (fixed in 0.1.45; check on the hardware).
2. Opening with another program in front (fixed in 0.1.46).
3. Position kept across closes and Blender restarts; behaviour on a second
   monitor and with a different Windows display scale.
4. Very long levels (the Add › Mesh menu, a modifier with many fields):
   capped height and scrolling with the wheel.
5. Dropdowns and color pickers opened inside the window near its edge.
6. Deck A and deck B menus open at the same time (both levels in one window).
7. A Blender dialog (file browser, "…" items of the Add menu) opened from the
   menu: the menu closes; the dialog works.

**Deck A (tasks 43–44)**
8. 1 (cursor to mouse) with the mouse over the 4-Mix window, over another
   area (Outliner), over another program: a warning, nothing moves.
9. Snap menu in Edit Mode (cursor to selected vertices; selection to cursor
   moves vertices) and in Pose Mode.
10. LEDs of 2/3/4 (axis) and the 1 s flashes on the hardware.

**Snapping (tasks 45–46, 49, 50)**
11b. The snap marker on the hardware: visible, and does the "nearest on
    screen" corner match what you aim at?
11c. S2 VOL (task 50) on the hardware: the whole travel 1 mm → 10 m, no
    flicker at rest, the "grid: …" note, and a grid move / cursor walk with
    a grid you can see (Top view, ortho).

**Delete and vertex pick (task 49)**
25. Delete: 5 s expiry and another key (any deck) disarming, on the hardware.
26. CUP vertex pick on a big mesh (over 5000 vertices: index order), in Edit
    Mode, and with a non-mesh active object (an error in the panel).
11. Grid and geometry while pushing with the platter (the push and the grid).
12. Geometry snapping to an object with modifiers (the evaluated mesh), to a
    large mesh (speed), and with nothing under the mouse.
13. *Snap With* set to CENTER / MEDIAN / ACTIVE in Blender's header.
14. Keyboard G/S with the magnet set by the VINYL (Blender's own snapping).
15. Scale on one axis (2/3/4 with RE) in both modes.
16. Rotation while snapping is on (should be unaffected; 90° mode unchanged).
17. VINYL LEDs on both decks after a deck switch, and after the snap is
    changed with Shift+Tab or the header.

**VINYL right (task 46)**
18. Select mode cycle in Edit Mode on deck B and on deck D; its LED; the
    orbit toggle in Object Mode; nothing in Pose/Sculpt Mode.

**Older open items (README)**
19. Encoder LED (note 1F) never seen lit.
20. Does the 4-Mix pause its input after a manufacturer SysEx?
21. Ctrl+Z after an inset/bevel/loop cut adjustment.
22. Key bounce on the delete's second press.
23. CUE MIX / S4 VOL jitter if they get bound.
24. Two Blenders: ownership switch while a grab or a menu is open.
