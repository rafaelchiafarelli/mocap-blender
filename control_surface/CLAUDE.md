# control_surface — MIDI control surfaces as an extension of Blender's interface

**Role:** Blender extension (add-on) that maps MIDI controllers (the
DJ-Tech 4-Mix; the Arduino Micro board, multi-device task 1) to Blender. Controls run Blender operators or the add-on's own
actions, and LEDs show Blender's state, whoever changed it. Plan:
`initiatives/control-surface/control-surface.md`.

**Entry points:**
- In Blender: the **DJ-Tech** tab in the 3D View sidebar (N panel), with
  Connect / Disconnect (`blender_glue.py:1465`).
- `register()` / `unregister()` in `__init__.py`.
- Pure Python: `Profile.load` (`profile.py:98`), `Mapping.load`
  (`engine.py:74`), `Engine` (`engine.py:162`).

**Inputs → Outputs:** a mapping (`mappings/*.json`) naming a device profile
(`devices/<device>.json`) + incoming MIDI → Blender operators and actions run;
Blender state → LED messages to the controller.

## Files

- `README.md` — quick start for the next change: how to use it, what each
  control does now, where to change what, build/install/test commands, open
  items.
- `docs/` (task 47) — the software documentation: `README.md` (index),
  `specification.md` (architecture, runtime model, data formats, input/LED
  processing, states and actions, features, errors, limits), `usage.md`,
  `testing.md` (suites, windowed checks, hardware, the open test list) and
  `diagrams/*.drawio` (01 components, 02 classes, 03 message flow, 04 LED
  update, 05–08 sequences: connect, button press, Properties menu + 4-Mix
  window, grab + snap; 09 state machines). The diagrams were written by a
  generator script, not kept; edit them in draw.io from now on. Excluded
  from the zip.
- `acoes-4mix.md` — Rafael's reference, in Portuguese: every control's
  action and LED, numbered, with Object/Edit Mode columns; then, for
  planning, Blender's mesh drawing tools (D1–D63, which have a control) and
  its floating menus (F1–F4). Keep it in step
  with the mapping on every change (a copy goes to the day's review folder
  on G:).
- `__init__.py` — `register()` / `unregister()`; imports `bpy` only inside
  them, so the pure modules import and test without Blender.
- `blender_manifest.toml` — extension manifest (id `control_surface`,
  Blender ≥ 4.2, `windows-x64`, GPL-3.0-or-later). Its `[build]` section leaves
  `tests/`, `tools/`, `docs/`, `README.md`, `acoes-4mix.md` and this file
  out of the zip.
- `profile.py` — device profile.
  - **Control types:** `button`, `absolute`, `relative`, and the output-only
    `light` and `meter`, which are not decoded (`profile.py:65`).
  - **Decoding:** `Profile.decode(b0, b1, b2)` (`profile.py:102`) turns a
    message into `(control, event)`, with event `press` / `release` / `cw` /
    `ccw` / `("value", b2)`. A relative control with a `center` gives `cw`
    above it and `ccw` below it, whatever the speed (`profile.py:152`).
    Multi-device task 1 (the Arduino): a button's `press`/`release` of two
    bytes matches any velocity (press = note-on with b2 > 0); a relative
    control with `cw`/`ccw` as `[b0, b1]` pairs takes the direction from the
    status byte (91 cw, 81 ccw); `decode` gives a control once per message
    (a note-off is also looked up as its note-on pair). Filter settings read
    by the engine: a button's `debounce_ms`, a relative control's
    `accumulate` and `idle_ms` (validated in `Profile.__init__`).
  - **LEDs:** `Profile.led(control)` (`profile.py:172`) gives the LED's
    `(b0, b1)` or `None`. `all_leds()` (`profile.py:159`) lists every LED
    address and `meters()` (`profile.py:168`) every level meter, for the
    intro.
  - **Layout** (multi-device task 13): `Profile.layout`, the optional
    `layout` of the JSON (sections of cells of control ids with `{layer}`
    templates), read by `surface_view`.
  - **Layers:** `Profile.layers` (`profile.py:81`) holds the controller's
    layers. A `select` layer takes the value of the last pressed control, and
    optional `channels` per value let any message on those status bytes select
    it (checked at `profile.py:86`). A `hold` layer is true while any of its
    controls is held.
- `engine.py` — the mapping format and its `validate()` (`engine.py:78`), and
  the `Engine`:
  - **Scales** (`scales` in the mapping): an absolute control (fader/knob)
    sets a size between `min` and `max` (`engine.py:330`), `default` until it
    moves; `Engine.scales` holds the current values. A binding's optional
    `scale` multiplies its numeric `args` (`_args`, `engine.py:384`).
  - **Bindings** have either an `operator` (with optional `call`:
    `EXEC_DEFAULT` by default, or `INVOKE_DEFAULT`, `engine.py:53`) or an
    `action` named by the Blender side.
  - **Layer states** are in `Engine.layers`: a select layer is `UNKNOWN`
    until it is first set, and a hold layer is `False`.
  - **`handle()`** (`engine.py:273`) sets select layers from the message's
    channel (`_track_channels`, `engine.py:235`) and from presses
    (`_track_layers`, `engine.py:245`), and resends every LED when a layer
    changes (`engine.py:276`, `engine.py:344`). Then, for each decoded event,
    it runs **only the first** binding whose control, event and optional
    `when` match (`engine.py:367`).
  - **Centre tap** (task 15): an absolute control with `center_tap` in the
    profile is ignored after Connect until its value equals the centre or
    two messages fall on opposite sides of it (`Engine._tap_ok`); then it is
    in `Engine.armed` for the rest of the session. Today: A/B/C/D FILTER
    and HI/MID/LOW (task 16), 64.
  - **Toggles** (task 18, `toggles` in the mapping): a button press steps
    to the next value (wrapping) before the bindings run; a state for `when`
    and indicators; first value at Connect.
  - **Deck animation** (task 18): a deck switch press plays `start_intro`
    on that deck's LEDs only (`_deck_animation`, from the layer's
    `channels`); a deck learned from a message's channel plays none.
  - **Flash** (task 23): a binding's `flash_ms` lights its button's LED for
    that long after it worked (not after an error or `CANCELLED`), over
    the indicators (`Engine._flash`: address → (until, look)); with
    `flash_blink: [on_ms, off_ms]` (task 57, validated: needs `flash_ms`,
    two ints > 0) the flash blinks instead.
  - **`value` bindings** (task 16): an absolute control's value goes to an
    action as `value=` (validated: absolute control + action).
  - **Hardware filters** (multi-device task 1, `Engine._filter` before
    `_dispatch`): `debounce_ms` holds a button's release back
    (`Engine._bounce`) until that time passed with no new press —
    `update()` → `_flush_filters` passes it on — so the Arduino's contact
    bounce (release + press 1–6 ms apart) gives one press and one release;
    `accumulate` passes one `cw`/`ccw` per n net messages (`Engine._acc`),
    restarting after `idle_ms`.
  - **Long press** (multi-device task 1, `long_press` in the mapping:
    `{control: ms}`): such a button also gives `tap` (released before `ms`,
    after its `release` bindings) and `hold` (fired once by `update()` at
    `ms`; `Engine._long`). The per-event work is `_dispatch` and the binding
    lookup `_bindings` (first match, `on_event` first).
  - **`on_event`** (task 49): an optional callable(control id, event) run
    for every decoded event of the owning Blender before its bindings.
  - **`look(cid)`** (multi-device task 13): the LED look a control should
    have now (a running flash, else the first matching indicator), for the
    floating windows; not used to drive the LEDs.
  - **`flashing(cid)`** (task 51): true while that control's LED is lit by
    a `flash_ms` (the deck A CUP's second-press window).
  - **`_fire()`** (`engine.py:393`) runs the operator or action and reports a
    raised error, or a `{'CANCELLED'}` result (`engine.py:406`), in
    `last_error`.
  - **`start_intro()`** (`engine.py:416`) plans the intro: every LED of the
    profile lights one by one, one every `INTRO_STEP_MS` (15 ms,
    `engine.py:55`), with the level meters rising; all stay lit
    `INTRO_HOLD_MS` (400 ms); then all go off. `_play_intro()`
    (`engine.py:445`) sends the due frames; when it ends, every LED is resent
    (`engine.py:455`).
  - **`update()`** (`engine.py:486`) plays the intro while it runs, and
    otherwise picks, for each physical LED, the first indicator whose `when`
    and `state`/`equals` match, then drives the LEDs.
  - **`state()`** (`engine.py:220`) answers layer states itself and asks
    Blender for the rest.
  - **`shutdown()`** (`engine.py:509`) turns the LEDs off, and clears what
    an interrupted intro lit.
- `leds.py` — `LedDriver` (`leds.py:11`): looks are off / `("on",)` /
  `("blink", on_ms, off_ms)`.
  - It sends a message only when an LED's value changes (`leds.py:24`).
  - A blink's phase restarts only when its look changes (`leds.py:18`).
  - `resend()` (`leds.py:44`) forgets what was sent, so the next tick sends
    every LED again.
- `grab.py` — the add-on's own modal grab/scale/rotate
  (snap marker, task 49: `_draw_snap_marker`, a POST_PIXEL handler shown
  during a grab — an orange ring with VERTEX/EDGE/FACE on the target, a
  white dot on the snapping point, or "snap: grid N cm" / "scale in steps
  of q" at the bottom left; moving, CLOSEST takes the selection point
  nearest the mouse on screen where the mouse is taking it — the nearest in
  3D swapped between top and bottom corners with the depth;
  snapping, task 45: in `_apply`, grid mode rounds a move's target
  `pivot + d` to `grid_size()` = the viewport grid (`blender_glue.grid_size`,
  S2 VOL; task 50 — the `step` before) on the moving axes, and a scale
  factor to multiples of 10 × `scale_step()` = `step`; geometry mode moves the selection's
  snap point — Blender's Snap With: CLOSEST = the nearest of the start
  origins, box corners or vertices, ACTIVE, else the pivot — onto
  `_snap_hit()` (`snap.Targets` built on first use), projected on the
  axis; a scale takes the factor that brings the nearest selection point
  onto it; rotation keeps its 90° mode)
  (`control_surface.grab`, tasks 18–20; both operators share the mixin
  `_Grab`, since subclassing a registered Operator broke Blender's class
  lookup, "unable to get Python class for RNA struct", task 56) and the deck's tool state: follows the mouse like G/S (the start is the first real mouse
  move, since an invoke from the timer may carry a stale position), adds the
  controller's pushes. **Recorded state** (task 56): `_snapshot` at the
  start; `request("save")` (SYNC; left click/Enter) applies, records
  (`_save`) and goes on from there (`_go_on_from_here`: base, mouse and
  pushes start over) — handled first in the tick, so pushes that came with
  it do not count; `request("abandon")` (OUT; right click/Esc) puts the
  record back (`_restore`) and ends, and for the selection also calls
  `end_tools` (the tool off); `request("confirm")` (another tool takes
  over) ends where it is; confirm/abandon detach the grab at once so another
  can start right away; `request("axis")` ignores the axis already running.
  **3D cursor target** (task 56): `CONTROLSURFACE_OT_grab_cursor`
  (`control_surface.grab_cursor`, `target` CURSOR, MOVE only, polls only on
  a 3D View) moves `scene.cursor.location` (`cstart` + the move; snapping
  with the cursor as the only snap point; nothing excluded). Rotation: the mouse's angle around the pivot (free: the view
  axis). Mesh Edit Mode (task 27): the targets are the selected vertices of
  `objects_in_mode_unique_data` through `bmesh` (`_edit_selection`,
  `_set_verts`), pivot their median, the cage their box; Esc restores the
  record even after a cage rebase (`self.saved`). Places objects through `location` (parent-aware),
  not `matrix_world`, which is stale right after a scale change. `state()`
  (axis, mode, target) feeds the `grabbing`/`grab_axis` states (selection)
  and `cursor_grabbing`/`cursor_axis` (cursor). `changed()` (task 57): the
  running grab is away from its record — `_apply` sets `shared["changed"]`
  from the offset it applied (move length, scale factor, angle; > 1e-6) or
  `base_is_record` false (the base moved off the record by a cage rebase or
  by leaving the 90° mode with an offset); a save or a reset to the record
  clears it, so IN, 2, 2 is unchanged until the platter turns.
- `add_menu.py` — the Add menu on deck A (task 26): `read_menu` calls the
  Blender menu classes' `draw()` with a recording fake layout (`_Recorder`:
  `operator`, `menu`, `operator_enum`, `operator_menu_enum`; the menu
  class's own helper methods are bound to the fake), so the items
  are Blender's (and add-ons'); `ROOT_MENUS` picks Shift+A's menu per mode.
  `toggle` (IN: open / enter / run and close — task 52: the run goes
  through `add_config.run`), `step`
  (platter, ~14 pulses per item), `back` (OUT short), `close_all` (SYNC L/A, or
  OUT held 0.5 s via `_add_out_down`/`_add_out_up`; task 40); items keep their
  Shift+A icons, shown in the 4-Mix window above the Properties menu
  (`menu_window`; `_redraw` calls `menu_window.follow()`); the fallback
  overlay is drawn with `blf`/`gpu` in a POST_PIXEL handler right of the
  toolbar, only while that window is not open. State `add_menu`.
- `add_config.py` — the settings of the object just added from the Add
  menu (task 52). `run(op, args)` runs the item with `undo=True` (one undo
  step, registered, so Blender's Adjust Last Operation panel is this one —
  without it the panel stayed on the previous Shift+A and changing it undid
  the controller's object away, Rafael 2026-11-23), then copies the
  registered operator's visible properties into a PropertyGroup made for it
  (`_make_group`/`_prop_def`: same types, limits, subtype/unit, static enum
  items; `WindowManager.control_surface_add_config`; every value set from
  the operator after registering, and the window manager's stored values
  deleted in `_drop_group` — they are kept under the field names and
  outlive the class, so a new group showed the last add's edited values and
  a change rebuilt the new object with them, location included: Rafael
  2026-11-24) and opens it as a
  Properties menu level (`props_menu.open_level`, `config=True`). Not the
  operator's own properties: Blender frees registered operators (Ctrl+Z,
  another operator, file load) while the window may still draw them; the
  operator is only found again by pointer (`_registered`). `flush()` (each
  `Session.tick`): ends when the level closed, the mode changed, the added
  objects or the registered operator are gone; on a changed value
  `_apply` redoes without Blender's undo — Object Mode removes the added
  objects (and their now unused data) and runs the operator again
  (EXEC_DEFAULT, the first run's values + the new ones, so location and
  rotation stay), Edit Mode restores `adjust`'s mesh snapshot and runs it
  again; the new values also go to the registered operator (Blender's panel
  matches); a failed run goes back to the last good values; before an
  Object Mode redo the active object and selection of before the first run
  come back (`_restore_selection`: Quick Fur works on the active mesh —
  found by the validation round, task 53). `end()` closes
  the level, frees the snapshot and, if values changed (and the mode is the
  same: not after a Ctrl+Z), pushes an undo step (`ed.undo_push`, works
  from the timer). State `add_config`.
- `adjust.py` — Inset / Bevel / Loop Cut adjusted by the platter (task 32):
  `start` keeps a copy of every Edit Mode mesh (`_snapshot`, a temporary
  Mesh datablock each), runs the operator; `change` records the platter
  (floats by the scaled amount, ints one per ~14 pulses); `flush` (once per
  `Session.tick`) restores the copy (`bm.clear()` + `bm.from_mesh`) and
  re-runs; a failing value falls back to the last good one; `end` frees the
  copies (`_free` skips a copy a Ctrl+Z already removed, task 52) (also from `grab.end_tools` through `END_TOOLS_HOOKS`). States
  `adjusting` (operator id or NONE), `adjust_active`. Not Blender's undo:
  `ed.undo` from the timer fails its poll or crashes Blender (2026-11-21).
- `props_menu.py` — the Properties menu on deck B (tasks 33–34; task 52:
  `open_level(title, build, config)` opens it on one level of its own,
  `config_open()` tells whether that level is an added object's settings): `_root_rows`
  lists the editor's tabs (`TABS`, Blender's order, filtered by the active
  object). Python-drawn tabs: `_panel_rows(bl_context, tab)` runs each
  PROPERTIES panel's `draw_header`/`draw` through `_FakePanel` +
  `_PropRecorder` (keeps `prop` with `invert_checkbox`, `operator` → action,
  `operator_menu_enum` → submenu of actions, `template_list` → pick the
  active item, `template_ID`/`prop_search`/ID pointers → datablock picker
  with New) and the context stand-in `_ButtonsContext` (context.camera,
  .material, .cloth, …); header-less panels are inlined. C-drawn:
  `_modifiers_rows` / `_constraints_rows` (RNA fields, Add menu, Apply /
  Delete). Nodes: `_surface_rows` (inputs of the shader plugged into the
  output). `toggle` / `step` (a float field moves by its RNA `step`/100 ×
  the S1 VOL factor, factors capped at 0.01; angles 1–10°) / `cancel`;
  `_sync_properties` sets the real editor's tab and expands the chosen
  modifier/constraint. States `props_menu`, `props_editing`. Task 37:
  panels sorted by `_panel_order` (bl_order, bl_ui._modules rank, index in
  the module's `classes` tuple = registration order, which is what the
  editor shows); an enum field opens its options as a level
  (`_enum_options`; the render engine is rebuilt from EEVEE, Workbench and
  `RenderEngine` subclasses, since dynamic enums only list the current
  value); text-less buttons are named by their enum argument
  (`_button_label`, e.g. shutter curve presets); `cancel` goes one level
  back, `close_all` closes (SYNC R/B, or OUT held `LONG_PRESS_S` 0.5 s,
  timed by `_props_out_down`/`_props_out_up` in `blender_glue.py`).
  The overlay (`_draw`) is skipped while the 4-Mix window is open
  (`menu_window`); `_redraw` calls `menu_window.follow()` on every change.
  Task 39 (a survey drawing every panel of every tab for a cube with cloth
  and particles, a camera and a light): `_ButtonsContext` answers None for
  members only the editor has (e.g. `particle_system_editable`) and has
  `path_resolve` (Custom Properties); fake panels and menus bind methods
  like an instance would (`add_menu.bind_like_instance`: static and class
  methods untouched — Output › Format's `draw_framerate` broke before);
  header-less panels sort first, as in the editor (Physics' "Enable physics
  for" buttons above Cloth). Remaining draw failures are only polls of
  panels that do not apply to the object.
- `menu_window.py` — the **4-Mix window** (task 38, made to follow the
  menus in task 42): `follow()` (called by both menus' `_redraw`) opens it
  when the Add or the Properties menu opens (`_open`: `screen.area_dupli` of
  the 3D View from a `temp_override` of the main window, screen named
  `WINDOW_SCREEN`, area turned into an NLA editor with header, channels and
  footer hidden, sidebar shown), refits it on every change (`_fit`) and
  closes it when both are closed (`_close`: saves the position,
  `wm.window_close`). `_settle` waits for the sidebar to draw, picks the tab
  `CATEGORY` "4-Mix", sizes, places and focuses the window. Size: the
  sidebar's width + 2 px, the level's rows (`_units`, counted by the panel's
  `draw`: `ROW_UNITS` per row, `CURVE_UNITS` per curve widget) × 20 px ×
  `ui_scale` + `MARGIN_UNITS`, capped at `MAX_HEIGHT_FRACTION` of the main
  window. Position: `control_surface_window.json` in Blender's config folder,
  else the main window's top right; kept on top of other programs while
  open (`oswindow.place`). `_watch` (every `WATCH_S`, 30 ms): once the
  window has settled, a mouse button going down with the cursor outside the
  window (`oswindow.outside_click`; on Blender or on another program) →
  `close_menus()` (both `close_all`, like SYNC). The keyboard focus is not
  watched: Blender hands it to the window under the mouse (seen
  2026-11-22), so a mere hover closed the menus (0.1.44), and with another
  program in front Windows keeps it there, so the window opened without it
  and closed at once (0.1.45).
  `CONTROLSURFACE_PT_menu_window` (`HIDE_HEADER`, polls on the screen name)
  draws the Add level and/or the Properties level with real widgets
  (`_draw_row`: `layout.prop` with `index`/`invert_checkbox`,
  `template_curve_mapping`, icons), cursor row `alert`; levels and actions
  are flat left-aligned buttons (`_pick_button` →
  `control_surface.menu_pick`: sets the index and runs that menu's
  `toggle`, i.e. IN); `_nav_row` has ← (`menu_back`: OUT) and ✕
  (`menu_close`: SYNC). Why NLA: probed 2026-11-22, its sidebar is the only
  one with a single tab and an opaque background (Image Editor: a tool
  header that does not hide, Tool/View tabs, a grid behind; Text, Node,
  Sequencer, Spreadsheet: extra tabs). Narrower than its sidebar, Blender
  hides the sidebar ("too small"). Tried and dropped (task 38): a panel
  inside a Properties editor (lands among the originals) and pinning a
  Properties editor to a Text.
- `oswindow.py` — Blender's OS windows through `user32` + `ctypes` (no-ops
  off Windows): `process_windows()` (visible top-level windows of this
  process; the new 4-Mix window is the one added by `area_dupli`),
  `foreground()` / `foreground_any()`, `rect()`, `place()` (client size,
  frame added, `HWND_TOPMOST` — `on_top=False`: `HWND_NOTOPMOST`, the cut
  monitor — no activation), `topmost()`, `focus()` (`SetForegroundWindow`; refused by
  Windows when Blender is not the foreground program); `place` and `focus` run inside
  `_os_call()`, and `not_nested` (fix 0000fd) wraps every add-on timer
  (`glue._timer`, `glue._grid_note_check`, `surface_windows._tick`,
  `cut_monitor._tick`, `menu_window._settle` / `_fit` / `_watch`): entered while
  a Windows call is in progress it returns `NESTED_RETRY_S` (0.05 s) without
  running, never None; `mouse_down()`
  (`GetAsyncKeyState` of the three buttons, held or pressed since the last
  call, so a quick click between two checks counts), `cursor()`, and the
  pure `outside_click(was_down, down, cursor, rect)`. Sets the user32
  signatures so handles are not truncated.
- `targets.py` — pinned targets (multi-device task 6): `Scene.control_surface_pins`
  (a collection of `CONTROLSURFACE_PG_pin` {`device`, `object` pointer}, saved
  with the .blend, survives renames); `pinned(device)` (pins whose object is
  still in the scene), `missing(device)` (pins to deleted objects),
  `pin_selection(device)` (the selection, active first, replaces that
  device's pins), `clear(device)`, `override(device)` (temp_override members:
  `active_object`, `object`, `selected_objects`, `selected_editable_objects`,
  `editable_objects`; in Pose Mode also `selected_pose_bones`,
  `selected_pose_bones_from_active_object`, `active_pose_bone`) and
  `acting_on(device)`, the context manager around a session's operators and
  actions. The real selection and mode never change. `SELECTION_OPERATORS`
  (Local View, View Selected, the snap operators, delete) read the bases'
  selection flags, not the context (the windowed check of 2026-11-29: Local
  View isolated the selected object): for them `selecting(device)` really
  selects the pins for the call and restores the selection and active
  object right after.
- `surface_view.py` (multi-device tasks 10, 13; pure) — what a device shows,
  from its profile's `layout` and its mapping: `View(engine, label_of)` with
  `current(cid, event)` (the binding that would run now: first whose `when`
  matches), `label(cid)` (that binding's `label`, else `label_of`; relative:
  "cw / ccw" when they differ; long press: "tap · hold: …"; a control with no
  binding: `FREE`, or its scale's name), `look(cid)` (`Engine.look`, else the
  `show` state lit when true; "free" without bindings), `value(cid)` (the
  `show` state, `fmt`), `status()` (the mapping's `status` + the scales) and
  `sections()` (the layout with `{layer}` resolved by `resolve` — a deck
  section follows the deck switch, the first value while UNKNOWN — each cell
  its lines (control, label, `+SHIFT` twin's label), look and value; a section's
  `pads` flag is kept). `apply_pads(sections, pad_of)` (epic direction, task 5): in a
  `pads` section each pad cell takes what `pad_of(cid)` says the pad holds — label (the
  stored object, "empty", "deleted"), the bank's role as its value, look and `rgb`; a
  pad outside the rules is free. `head_lines(device, status, acts_on, standby, per_line=6, max_chars)`
  (task 7, width in task 8): the window header as lines, the device and the status items,
  a new line after six items or before one would pass `max_chars` (an item is never
  split), always ending in "acts on: …" (the pins, or "selection"); `refresh` passes
  the window's width over `HEAD_CHAR_W`.
- `surface_windows.py` (multi-device tasks 10, 13) — **`refresh()`** (0.1.65,
  from `blender_glue._timer`, at most every `REFRESH_S`; forced on a window's
  first settle and on the overlay toggle) builds `_lines` (the overlay) and
  `_views` (each open window's header and sections, read inside
  `targets.acting_on`); the draw handlers only paint those — reading
  Blender's state while drawing crashed Blender (C, main thread) when deck
  A's IN opened the 4-Mix window: overlay on = crash, off = none, Rafael
  2026-11-29. The **overlay**: `_draw_overlay` (a `SpaceView3D` POST_PIXEL
  handler, only in the main window's 3D Views — not in a window that
  `area_dupli` is building) draws the lines of `overlay_lines()` bottom right, one per session (status, "acts on" the
  pins, standby), while `overlay_on` (panel toggle); the **device windows**:
  `toggle/open_window(key)` (`screen.area_dupli` of the main window's 3D
  View, screen `SCREEN_PREFIX` + the session key, area a Text Editor with
  no text, header/footer/sidebar hidden; OS window found by
  `oswindow.process_windows()` before/after), `_tick` (every `REDRAW_S`
  0.1 s while one is open: `_settle` sizes it by `layout_size(sections, k, head)`
  — `head` the number of header lines (task 7) — and places it
  — remembered position from `control_surface_device_windows.json` in
  Blender's config folder, else near the main window — closes the windows
  whose session left, redraws the rest), `_draw_window` (a `SpaceTextEditor`
  POST_PIXEL handler, only on those screens: header lines from
  `head_lines` (device, status, "acts on"); per section a title and a grid of cells, `_draw_cell`
  coloured by look as in the mockups; sections with `beside` share a row,
  `rows_of`; the states are read inside `targets.acting_on(device)`, so a
  device with pins shows its pins' keys — on orange, blink alternating every
  `BLINK_MS`/2 with an orange border, off grey, free dark — name, labels,
  ⇧ SHIFT label in gold, value), `close`/`close_all` (save the position).
  The SMC-PAD (epic direction, task 5): `refresh` runs `apply_pads` with `_pad_of`
  (the 16 slots `smc.visible()` shows → the rules' bank, `board.info`, `rules.look`,
  the object from `pad_objects.stored`) and puts `_pad_status` (preset, bank and its
  role, or "reading the device…") before the mapping's status; `_draw_cell` paints a
  cell with an `rgb` in that colour (blinking: 35 % on the off half), dark text on
  light colours.
- `trace.py` (0.1.66) — a trace for an intermittent crash: `start(header)`
  (at each connect; the file starts over at the first), `write(line)`,
  `stop()` (when the last device disconnects), and the decorator
  `traced(name)` ("> name" / "< name", flushed at once) on the timers and
  window calls: `glue._timer`, `glue._grid_note_check`, `menu_window.follow`
  / `_open` / `_close` / `_settle` / `_fit` / `_watch`, `surface_windows.refresh`
  / `open_window` / `close` / `_tick` / `_settle`, `oswindow.place` / `focus`;
  `Session._tick` writes each incoming message. File
  `%TEMP%\control_surface_trace.log`, cut at `MAX_BYTES` (20 MB).
- `snap.py` — snapping (task 45). The state is Blender's magnet:
  `mode()` is `off` (`use_snap` off), `grid` (elements only GRID /
  INCREMENT) or `geometry` (any other element); `cycle()` (VINYL MODE)
  sets off → `{GRID}` → the last geometry elements (default VERTEX, EDGE,
  FACE) → off, so the keyboard's G/S follow it too. `round_to` /
  `grid_point` round to a grid. `Targets(context, exclude)` takes once the
  world vertices and edges of the visible meshes other than the excluded
  ones (evaluated meshes, numpy; Edit Mode: the edited meshes' unselected
  vertices; up to `MAX_VERTS`); `find(context, region, rv3d, mouse,
  elems)` projects them and returns the nearest vertex, else edge point,
  within `RADIUS_PX` × ui_scale, else the face under the mouse
  (`ray_under_mouse`, skipping excluded and edited objects; it steps past an
  excluded surface by max(1 mm, 1e-5 × distance), up to 64 times — 0.1 mm
  kept re-hitting the same face far from the camera, task 49).
- `tour.py` (task 49, pure numpy) — `vertex_tour(co, start)`: vertex
  indices in a nearest-neighbour walk from the vertex nearest `start`, so
  the deck A vertex pick goes to a neighbour; index order above `TOUR_MAX`
  (5000). Tested in `blender_smoke.py` (WSL's Python has no numpy;
  `tests/test_tour.py` skips there).
- `grid_sizes.py` (task 50, pure) — `SIZES` (1-2-5 series, 1 mm to
  10 m), `pick(value, current)`: the index for the S2 VOL value, keeping the
  current one within `HYSTERESIS` (0.15 of a step) past a boundary, so a
  fader jittering by ±1 does not flip the grid; `nearest(size)`;
  `label(size)` ("5 mm", "2 cm", "1 m").
- `smc_pad.py` (multi-device task 17, 0.1.68) — M-VAVE SMC-PAD settings,
  pure: `build` / `parse_reply` (7-bit packing, checksum), `write_message`
  refuses anything but a knob mode, a pad colour or the current preset;
  `slot_of` (bank × 16 + pad + transpose); `SmcPad` reads globals and the 8
  presets on Connect, sets preset 1 and every knob to relative, keeps the
  looks asked with `set_look`, re-reads the globals every 250 ms, writes only
  what differs, and puts everything back (`begin_restore`). A device that
  stops answering counts as gone and is read again every 2 s.
  - Gotcha: one request at a time (`WINDOW`). With 8 at once the device
    never finished answering (2026-12-03).
  - Gotcha: on standby the originals stay with the other Blender's writes; two
    Blenders on one SMC-PAD can save each other's colours as the originals.
- `pads.py` (multi-device task 7, 0.1.69) — pads that stand for objects, pure:
  `Rules` checks a mapping's `pads` (banks, gestures, colours, times; an error
  stops Connect before a port is opened), `Pads` turns notes into tap / hold /
  double / chord and works out the looks every 100 ms. A pad message waits for
  a globals read made after it arrived, because the bank may have just changed.
- `pad_objects.py` (task 7) — `Scene.control_surface_pads` (device, preset, slot,
  object pointer) and `Board`: what each pad action does and what a pad shows.
  - Gotcha: a pad and the target are scene data, not undo steps of their own.
- `acoes-smc-pad.md` — Rafael's reference for the SMC-PAD, in Portuguese; keep
  it in step with `mappings/m_vave_smc_pad.json`. Excluded from the zip.
- `mappings/m_vave_smc_pad.json` — the rules (Rafael changes them while
  modeling) and no bindings yet (task 18).
- `mappings/m_vave_smc_mixer.json` (epic direction, task 6) — no bindings: it lets
  the SMC-Mixer connect and open its window (every control free) until the
  character's channels (multi-device tasks 8–12).
- `shots.py` (epic direction, task 1; pure) — shots = timeline markers bound to a
  camera (`(frame, camera name)` pairs): `build(markers, start, end)` → `Shot(index,
  start, end, camera, marker)` (shot 1 starts at the scene start or its marker if
  earlier, as Blender shows the first marker's camera before it; each runs to the frame
  before the next marker, the last to the scene end; one marker per frame counts),
  `index_at`, `step` (the neighbour's start), `start_here` / `end_here` (the marker
  moves allowed between the neighbours; the last shot's end is the scene end),
  `loop_range`, `label` ("3 / 12"), `Pulses(per)` (platter pulses → steps, the rest
  kept, reset on a change of direction) and `Crossfade(low=54, high=74)` (task 3:
  `feed(value)` is True when the fader passes from one side to the other; the band
  between is no side, so CUE MIX-like jitter never cuts; the first value only tells
  the side).
- `cutting.py` (epic direction, task 1) — the cutting desk's actions and states on
  Blender's timeline, merged into `blender_glue.ACTIONS` / `STATES` / `ACTION_LABELS`
  (`cutting.ACTIONS` …): `frame_jog(pulses)` (`FRAME_PULSES` 4 a frame, stops the
  playback), `shot_jog(pulses)` (~14 a shot), `shot_step(delta)`, `shot_start_go()`,
  `play_toggle()`,
  `shot_start_here()`, `shot_end_here()`, `cut_here(camera="")` (a marker bound to the
  camera — empty: `preview_camera()` — at the current frame; a marker already there is
  rebound, named after the camera if it was unbound; also sets `scene.camera`),
  `crossfade(value)` (task 3: on a crossing, `cut_here` to the camera in
  preparation; none, or the one already on air → an error in the panel),
  `cut_delete_arm()` / `cut_delete_confirm()` (the marker that starts the current shot;
  armed `ARMED_S` 5 s, any other key disarms through `on_event`, called from
  `blender_glue.on_event`), `shot_loop_toggle()` (the scene's preview range = the
  current shot) and `follow()` (from `blender_glue._timer` and after every command: the
  range stays on the shot the frame is in; turning the preview range off elsewhere
  turns the loop off). Every change of the markers or range pushes one undo step
  (`ed.undo_push`). `preview_camera()`: the one camera among the SMC-PAD's pins
  (`targets.pinned("m_vave_smc_pad")`), read from the .blend, not from the device
  (decision D3); `on_air_camera()`: the current shot's camera, else `scene.camera`.
  States `shot_loop`, `cut_armed`, `shot`, `shot_range`, `on_air`, `preview_camera`
  (a name or NONE), `preview_ready`, `at_shot_start` (task 2's LEDs).
  `play_toggle()` runs `screen.animation_play`, which toggles.
- `monitor_view.py` (epic direction, task 4; pure) — what the cut monitor shows:
  `strip(shots, start, end, frame, width, loop)` (blocks as long as the shots over the
  scene's range widened to the shots, `MIN_BLOCK` 2 px, the current shot `on_air`, and
  `loop` while the loop is on; the playhead's x), `camera_line(name, lens, fstop,
  focus, ortho)`, `thirds(rect)`, `frame_rect(points)` (None if a corner is behind).
- `cut_monitor.py` (epic direction, task 4) — the **cut monitor** window, opened from
  the panel (`control_surface.cut_monitor`, `CLASSES`): `open_monitor()` copies the
  main window's 3D View (`screen.area_dupli`, screen `SCREEN_NAME`); the first `_tick`
  places it (`oswindow.place(on_top=False)`; size `SIZE` or the position saved in
  `control_surface_cut_monitor.json` in Blender's config folder) and `_split`s it with
  `screen.area_split` (a strip below — the smaller area, made an empty Text Editor —
  and two 3D Views above; `_areas` holds air / prep / strip by `as_pointer()`, the
  sides set by `_sides` on the next tick, ordered by x — right after `area_split` both
  views still report the same x, and sorting then put on air on the right, task 8); `_setup_view` turns on the local camera, camera view, and hides
  headers, toolbar, gizmos, floor, axes, cursor, text. Every `REDRAW_S` (0.1 s) `_tick`
  locks the left view to `cutting.on_air_camera()` and the right one to
  `cutting.preview_camera()`, runs `view3d.view_center_camera` when a view's camera
  changes, and prepares `_data`: per view the title (ON AIR red / IN PREPARATION
  green), `_camera_info` (lens, f-stop and focus distance when depth of field is on)
  and the camera frame on screen (`view_frame` corners through
  `location_3d_to_region_2d`); the strip from `monitor_view.strip` with a head line
  (frame, shot, range, loop). The draw handlers only paint `_data`: `_draw_view`
  (`SpaceView3D` POST_PIXEL, only on that screen: frame border, thirds, title bar;
  without a camera in preparation a note) and `_draw_strip` (`SpaceTextEditor`
  POST_PIXEL: blocks, the on-air one outlined red, the loop's orange, the playhead).
  `close()` saves the position; `unregister()` closes it and removes the handlers.
- `knob_select.py` — `pick(n, anchor, value)`: the object index for a
  centre-tap knob's position, proportional (the travel is split evenly over
  the objects; the ends land on the last/first). Pure.
- `usb_names.py` (fix 0000fc) — which USB device a WinMM port belongs to:
  `products()` walks cfgmgr32's present `SWD\MMDEVAPI\MIDIU_*` devices
  (friendly name = the port name) up to the USB interface and reads its
  bus-reported description (the product the device itself reports, e.g.
  `SMC-PAD`, `SMC-Mixer`); `{}` off Windows. Pure: `product_of(name,
  products)` (a name cut at 31 WCHARs matches by prefix), `accept(name,
  product, products)` (exactly that product, so an unknown or shared name is
  refused). `DRV_QUERYDEVICEINTERFACE` gave WinMM error 11 under Windows MIDI
  Services (2026-12-06), hence the name lookup.
- `winmm.py` — Windows MIDI through `winmm.dll` + `ctypes`: `list_ports()`
  (`winmm.py:108`), `find_port()` (`winmm.py:123`; optional `accept(name)`
  filter, fix 0000fc), `MidiIn` (`winmm.py:137`,
  callback on a WinMM thread) and `MidiOut` (`winmm.py:227`).
  - **SysEx** (multi-device task 16, 0.1.67; used by a session whose profile has `state`):
    `MidiIn(..., on_sysex=f)` joins parts and calls `f(bytes)` from its own
    thread (`winmm.py:180`), giving each of 8 buffers back after every message.
    `MidiOut.send_sysex()` (`winmm.py:242`) queues the message and returns; a
    thread sends (`winmm.py:265`). A failure is in `sysex_error`; once the
    driver holds a message over 2 s, `stuck()` (`winmm.py:260`) is true and
    `send_sysex` raises.
  - Gotcha: `MidiOut.close()` waits up to 2 s for the thread; if the driver
    never lets go it leaves the port open rather than hang Blender.
- `blender_glue.py` — the Blender side:
  - **`Session`** (`blender_glue.py:1167`) loads mapping + profile, validates
    the mapping against `STATES` and `ACTIONS`, finds and opens the ports by
    `port_name_contains` (and, with the profile's `usb_product`, only ports
    of that USB device: `usb_names`, fix 0000fc; otherwise "no port of the USB
    device …" with each candidate's device; `port_names` go to the debug log
    header and the trace's connect line), builds the `Engine`, and starts the intro unless
    `intro=False` (`blender_glue.py:1247`). `key` = the mapping's file stem,
    `status` its panel text; `tick()` sets `_current` around `_tick()`. The
    engine gets `run_op` / `run_act`, which wrap `run_operator` /
    `run_action` in `targets.acting_on(device)` (task 6: a device with pins
    acts on them).
  - **Several devices** (multi-device task 2): `_sessions` (mapping stem →
    Session), `MAPPINGS` (the bundled ones, the panel's rows: 4-Mix, Arduino,
    SMC-PAD and — epic direction, task 6 — SMC-Mixer), `_status`
    (text of a row not connected), `session_for(device)`, `connect
    (mapping_path)` (replaces only that key), `disconnect(key=None)` (one, or
    all), `connect_all()` (every plugged-in bundled mapping, errors per row);
    a disconnect also closes that device's window (task 13);
    owner file per device (`owner_file`; the 4-Mix keeps
    `control_surface_owner.txt`); `step_value()` reads the running session's
    `step` (decision D3), `_cup_lit` the 4-Mix's session.
  - **The timer:** one `bpy.app.timers` tick every 20 ms
    (`blender_glue.py:26`) for every session: drains its input queue and
    updates its LEDs; an exception goes to that session's `status`.
  - **`STATES`** (`blender_glue.py:96`):
    - `object_mode` (`blender_glue.py:32`);
    - `view_perspective` (`blender_glue.py:42`): `PERSP` / `ORTHO` /
      `CAMERA` of the first 3D View, or `NONE`;
    - `view_axis` (`blender_glue.py:56`): which of `AXIS_VIEWS`
      (`blender_glue.py:49`) the first 3D View looks along, else `NONE`
      (also `NONE` in camera view);
    - `orbit_selection`: Preferences → Navigation → Orbit Around
      Selection (`True`/`False`).
  - **`ACTIONS`** (`blender_glue.py:983`):
    - `camera_move(x, y, forward)` (`blender_glue.py:139`) moves the scene
      camera in metres along its own right/up axes and its view direction (a
      dolly; the lens is not touched);
    - `view_move(x, y)` (`blender_glue.py:150`) moves the first 3D View's
      centre in metres along the view's right/up (the same directions as
      `view_pan` PANRIGHT/PANUP);
    - `view_projection(type)` sets the first 3D View to `ORTHO`/`PERSP`
      (leaves camera view);
    - `select_by_knob(value, knob)` (task 16) selects one object of
      `outliner_objects()` (visible, selectable, Outliner order) through
      `knob_select.pick`; the anchor (active selected object or none) is
      taken when the knob leaves the centre and dropped at the centre and
      at Connect;
    - `cursor_to_mouse()` (task 43) invokes
      `CONTROLSURFACE_OT_cursor_to_mouse`: its `invoke` reads the window's
      last known mouse position (`event.mouse_x/y`), finds the 3D View
      region under it and runs Blender's `view3d.cursor3d` (Shift + right
      click: surface projection) there; elsewhere a warning, `CANCELLED`;
      (unbound since task 56; with geometry snapping it moves the cursor
      onto `snap.Targets.find` under the mouse);
    - `cursor_grab_start(axis)` (task 56, deck A 1–4; replaces task 43's
      `cursor_axis_toggle`/`cursor_move`): confirms a running grab, ends
      the vertex pick and invokes `control_surface.grab_cursor` FREE/X/Y/Z;
      `cursor_save()` (SYNC L/A): the cursor grab's `request("save")`, or
      the pick records the cursor (`_pick["saved"]`); `cursor_out()` (OUT
      L/A): the grab's `request("abandon")`, or the pick puts the cursor
      back at its record and ends; `_cursor_grab_end()` (deck A's CUP / CUE
      / PLAY/PAUSE and IN, through `on_event`) confirms the cursor grab
      where it is. States `cursor_grabbing`, `cursor_axis` (its axis, else
      NONE), `cursor_moving` (the cursor grab or the pick),
      `cursor_changed` (task 57: the cursor grab's `grab.changed()`, or the
      pick's cursor off its record); `grab_changed` is the selection grab's
      `grab.changed()`;
    - deck C (task 56): `tool_out()` (OUT L/C) abandons a running grab of
      the selection and `grab.end_tools()`; state `tool_on` (that grab, or
      scale/rotate armed); `grab_save` → `request("save")`,
      `rotate_snap_off` → `grab.rotate_snap_off`; `grabbing` / `grab_axis`
      are the selection's grab only (`_grab_of`);
    - `snap_cycle()` (task 45) → `snap.cycle()`; state `snap_mode`;
      `step_value()` gives the `step` scale to `grab.scale_step`;
    - `grid_set(value)` (task 50, S2 VOL): `grid_sizes.pick` with the
      current index (`_grid_index`, else the nearest to the present grid)
      → `overlay.grid_scale` of every 3D View; on a change, the note
      "grid: …" in the viewports' bottom left for `GRID_NOTE_S` (1.5 s,
      `_draw_grid_note`, removed by `_grid_note_check`). `grid_size()` reads
      the grid scale of the context's 3D View, else the first one (1 m
      without one): the grid of the grid snapping, whoever set it;
    - Arduino, mapping 0.1.63: `second_step(delta)` (± the scene's fps,
      clamped to start/end), `frame_step(delta)` (`_stop_playback` —
      `screen.animation_cancel` restore_frame false — then ±1),
      `marker_add()` (`timeline_markers.new("F_<frame>")`, none if one is on
      the frame), `marker_step(delta)` (next/previous marker, else end/start),
      `interpolation_cycle()` (`MAIN_INTERPOLATIONS` Constant → Linear →
      Bezier on `_target_keys`), `keyframe_step(next)` (`screen.keyframe_jump`,
      its cancel swallowed), `shading_cycle()` (wraps); state `marker` (the
      marker on the current frame);
    - Arduino (multi-device task 1, unbound since 0.1.63 but kept): `shading_step(delta)` (the first 3D
      View's shading along `SHADINGS`, stopping at the ends),
      `interpolation_step(delta)` / `easing_cycle()` (`_keys_step` on
      `_target_keys`: the keys selected in an open Graph Editor / Dope Sheet,
      else the keys on the current frame, of the selected objects — in Pose
      Mode only the selected bones' F-curves; `_fcurves` reads the slotted
      action's channelbag through `bpy_extras.anim_utils`; no keys →
      RuntimeError "no keyframes"), `undo()` / `redo()` (`_end_controller_work`
      — grab tools, adjust, the added object's settings, both menus, the
      vertex pick, the armed delete — then `ed.undo`/`ed.redo` with the
      window in the context; from the timer they work with nothing held,
      probed 2026-11-29, and fail their poll in `blender -b`). States
      `shading`, `xray`, `playing` (`_playing`: the context screen, else the first 3D View's window's — the timer has none), `local_view`, `key_interpolation`,
      `key_easing` (for the overlay; the board has no LEDs);
    - `orbit_selection_toggle()` flips Orbit Around Selection. Actions, not
      `wm.context_set_enum`/`wm.context_toggle`: those return
      `{'CANCELLED'}` for non-undo data and would show as an error.
  - **`run_operator()`** (`blender_glue.py:1067`) runs an operator with a
    3D View context override and the `call` execution context; `undo=True`
    passes bpy.ops' undo flag, with the window but no area in the context
    (task 52; a registered operator lays out Blender's Adjust Last Operation
    panel in the context's area at once, and from the timer, right after the
    4-Mix window closed, there was no GPU context: crash in
    `GPU_matrix_ortho_set` adding a Circle, 2026-11-23; without an area the
    panel is laid out on the next redraw; only `add_config.run` uses it —
    the other bindings make no undo step, bug
    `initiatives/bugs/epics/control-surface/tasks/1-controller-operators-make-no-undo-step.md`).
  - **Labels** (multi-device tasks 10, 13): `binding_label(b)` names a
    binding without `label` for the windows: `ACTION_LABELS` (text, or a
    function of the args), else the operator's RNA name plus its `mode` /
    `type` / `delta` (special cases: `object.mode_set` → "Edit Mode",
    `object.transform_apply` → "Apply Location"). States `frame` and `grid`
    (the grid's label) are for the status lines.
  - **Operators and panel:** Connect / Disconnect / Debug take a `mapping`
    (stem; empty = all, "Connect all"); the panel has a box per device with
    its status, standby, debug button, a window button
    (`control_surface.device_window`, task 13), "acts on: …" with Pin selection /
    clear (`control_surface.pin`, task 6) and the deleted pins, and also
    shows the layer states; "Overlay in the 3D View" (`control_surface.overlay`,
    task 10) above the boxes; the layer states
    (`blender_glue.py:1666`), the scales in cm (`blender_glue.py:1684`) and
    the viewport grid.
- `devices/dj_tech_4mix.json` — DJ-Tech 4-Mix profile: 170 controls
  (125 buttons, 30 absolute CCs, 9 relative controls, 4 lights, 2 meters),
  plus `layers`, `notes` and an `unverified` list.
  - Transcribed on 2026-11-20 from the manual's MIDI map (4 pages scanned to
    `G:\mocap-studio-downloads\manual-djtech\`, not committed). Rafael's
    spreadsheet `G:\mocap-studio-downloads\DJTech 4Mix MIDI mapping.xlsx` was
    the first source. Atomix Virtual DJ's 4-Mix map (2012, uploaded by
    Rafael, not committed) added `PH VOL` (CC 1C) and the LED on
    `NAVIGATION push` (note 1F). Edited by hand from now on.
  - The deck layers list the deck channels (notes and CCs) as `channels`.
  - Its `notes` keep the hardware findings (LED checks, decks not settable,
    the SysEx Device Inquiry answer, the Virtual DJ findings, CUE MIX noise).
  - `layout` (multi-device task 13): top row (8 columns), deck
    `{deck_left}`, the four FILTERs, deck `{deck_right}`, as in the mockup.
- `devices/arduino_micro.json` — Arduino Micro profile (multi-device task
  1, probed 2026-11-29; logs in `G:\mocap-studio-downloads\review\2026-11-29\`,
  not committed): 11 controls — `BTN 1`–`BTN 5` (notes 01–05, channel 1),
  `ENC 1 push`/`ENC 2 push`/`ENC 3 push` (notes 06/00/07), `ENC 1`/`ENC 2`/
  `ENC 3` (notes 01/00/02 on channel 2, 91 cw / 81 ccw), all keys
  `debounce_ms` 30, encoders `accumulate` 4 / `idle_ms` 200; no LEDs; `notes`
  keep the findings (bounce, noisy encoders).
- `devices/m_vave_smc_pad.json` — M-VAVE SMC-PAD profile (multi-device task
  4, probed over USB 2026-12-01 to 03; logs in `G:\mocap-studio-downloads\review\`,
  not committed): 29 controls — `PAD 1`–`PAD 16` (notes 36–51, channel 10),
  `KNOB 1`–`KNOB 8` (CC 30–37, relative: 127 cw, 0 ccw), `LEFT`, `RIGHT`,
  `PLAY`, `PAUSE`, `REC` (CC 25–29); `usb_product` SMC-PAD (fix 0000fc). `notes` keep the
  findings, `unverified` what was not tried, and `sysex` the settings messages
  (colours, knob mode, bank, transpose); `Profile` ignores the last two.
  `layout` (epic direction, task 5): Pads (4 × 4, PAD 1–4 on top — the device's
  order is to be confirmed — a `pads` section), Knobs beside, Buttons.
  The knobs arrive absolute until mode 3 is written to the device.
- `devices/m_vave_smc_mixer.json` — M-VAVE SMC-Mixer profile (the plan's
  VAVE6412; multi-device task 5, probed over USB 2026-12-03; logs in
  `G:\mocap-studio-downloads\review\2026-12-03\`, not committed): 59 controls —
  `FADER 1`–`8` (pitch bend, 128 positions, `absolute` on `[E0+n, 00]`),
  `KNOB 1`–`8` (CC 16–23, 01 cw / 41 hex ccw), `SQUARE` / `R` / `S` / `M` 1–8 and
  11 bottom buttons, LEDs by note on 37 of them. First (Mackie) bank only. No
  bindings yet (tasks 8–12); `usb_product` SMC-Mixer (fix 0000fc). `notes` / `unverified` as in the SMC-PAD.
  `layout` (epic direction, task 6): one column per channel (KNOB, SQUARE, R, S, M,
  FADER rows × 8) and the bottom row in Rafael's order.
  - Gotcha: the second bank's `SQUARE 1`–`4` share CC 20–23 with the first
    bank's `KNOB 5`–`8`; their values (7F / 00) decode to nothing.
- `mappings/arduino_micro.json` — its mapping (0.1.63, Rafael 2026-11-29):
  ENC 1 `second_step` ±1 (push free), ENC 2 `marker_step` ±1 / push
  `interpolation_cycle`, ENC 3 `frame_step` ±1 / push `marker_add`, BTN 1
  Insert Keyframe, BTN 2 / BTN 3 `keyframe_step` previous / next, BTN 4
  X-Ray, BTN 5 `shading_cycle`; each binding's `label`, `show` (ENC 1 frame,
  ENC 2 marker / key interpolation, ENC 3 playing, BTN 4 xray, BTN 5
  shading) and `status` (tasks 10, 13). No `long_press` any more (the
  engine keeps it).
- `mappings/blender_modes.json` — the bundled (and default) mapping
  (Rafael, 2026-11-20; task 13: `status` mode / decks / snap / grid, no
  labels — `binding_label` names them):
  - **Modes**, through `object.mode_set`:
    - S1 PLAY → `OBJECT` and S2 PLAY → `EDIT`; the LED of the current
      mode's PLAY button blinks 200 ms on / 200 ms off.
  - **A–D** (task 14, replacing the old mode buttons): A →
    `view_projection` toggle (`when` ORTHO → `PERSP`, otherwise → `ORTHO`;
    task 15), B → `PERSP`, C → `view3d.view_all`, D →
    `view3d.view_selected`.
  - **Axis views** (`view3d.view_axis`), pressed again in that view → the
    opposite side (a `when` on `view_axis`, then a binding without):
    - CUE C → `RIGHT` / `LEFT` (Numpad 3 / Ctrl+Numpad 3);
    - CUE A → `FRONT` / `BACK` (Numpad 1);
    - CUE B → `TOP` / `BOTTOM` (Numpad 7);
    - their LEDs follow `view_axis`: on in the first-press side (Right,
      Front, Top), blinking 200/200 ms on the opposite side, off in any
      other view, so they go off once the view is orbited away.
  - **C FILTER** (`value`) → `select_by_knob`.
  - **Deck C clears** (task 23): CUP → `object.location_clear`, CUE →
    `object.rotation_clear`, PLAY/PAUSE → `object.scale_clear`, each with
    `flash_ms` 2000.
  - **Deck C applies** (task 24): SHIFT + CUP / CUE / PLAY/PAUSE →
    `object.transform_apply` with only `location` / `rotation` / `scale`
    true, `flash_ms` 2000 (the SHIFT note shares the unshifted LED).
  - **Deck A** (task 26): IN → `add_menu_toggle`, OUT → `add_menu_cancel`
    (task 28: closes the menu; it blinks while the menu is open) and the
    left platter → `add_menu_step` while the menu is open; IN's LED on while
    it is open.
  - **Deck A, the added object's settings** (task 52; bindings with `when`
    `add_config` placed before every other deck A binding): IN →
    `props_toggle`, the left platter → `props_step` (scaled by `step`),
    OUT → `props_out_down`/`props_out_up` (short: close, long: close),
    SYNC → `props_close`; IN lit (blinking while editing), OUT blinking. The
    deck B controls drive the same level.
  - **Deck A, 3D cursor** (task 43; task 56: moved like deck C moves an
    object; task 54: 1–4 have `when` add_menu and add_config false, and
    deck A's IN — `on_event` — ends the cursor grab and the vertex pick, so
    the Add menu interrupts the cursor): 1/2/3/4 → `cursor_grab_start`
    FREE/X/Y/Z (the mouse in the view plane or along the axis, plus the
    platter); during the grab (`when` cursor_grabbing, placed first)
    another number → `grab_axis`, the same one nothing; that button's LED
    on while `cursor_axis` is its axis (1: FREE); deck A's CUP, CUE,
    PLAY/PAUSE, with or without SHIFT, end it where it is
    (`blender_glue.on_event`, `AXIS_OFF_KEYS`, task 51); the left platter
    (after the Add menu's and the pick's bindings) → `grab_push` ±1 ×
    `step`; SYNC L/A → `cursor_save`, OUT L/A → `cursor_out` (both `when`
    cursor_moving; OUT blinks 200/200 ms while it is true; SYNC lit while
    `cursor_changed`, and blinks 3 times when it records, task 57).
  - **Deck D, the cutting desk** (epic direction, task 2, 0.1.72; replaces
    dj-tech task 60's Edit Mesh plan): right platter → `frame_jog` ±1
    pulse, SHIFT + platter → `shot_jog`; PLAY/PAUSE → `play_toggle` (lit
    while `playing`), CUE → `shot_start_go` (lit while `at_shot_start`), IN
    → `shot_start_here`, OUT → `shot_end_here` (both `flash_ms` 1000; deck
    D's OUT no longer arms the delete, and it disarms it like any other key:
    `blender_glue.on_event`), RE → `shot_loop_toggle` (blinks while
    `shot_loop`), 1 / 2 → `shot_step` −1 / +1, 3 → `cut_here` (lit while
    `preview_ready`), 4 → `cut_delete_arm`, then with `cut_armed` →
    `cut_delete_confirm` (blinks 150/150 armed). In every mode.
    CROSSFADER (`value`) → `crossfade` (task 3, 0.1.73).
  - **VINYL MODE by side, not by deck** (task 46, Rafael 2026-11-22: the
    button sits apart from the deck buttons): left (L/A, L/C) →
    `snap_cycle` in every mode (task 45), LED on for `snap_mode` grid,
    blinking for geometry; right (R/B, R/D) → `select_mode_cycle` in Edit
    Mode (LED off/on/blink for vertex/edge/face, `mesh_select_mode`), and
    `orbit_selection_toggle` in Object Mode (LED blinking while it is on,
    shown in Object Mode only).
  - **Deck A, CUP vertex pick** (task 49): CUP L/A → `cursor_cup`: the
    cursor to the active object (`view3d.snap_cursor_to_active`); again
    while CUP's LED is still lit (task 51: `_cup_lit` →
    `Engine.flashing("CUP L/A")`, the binding's `flash_ms` 3000; without a
    session `CUP_AGAIN_S`, 3 s) → the vertex pick (`_pick`: the active mesh's
    world vertices, evaluated in Object Mode / the edit mesh in Edit Mode,
    ordered by `tour.vertex_tour` from the cursor; state `cursor_pick`, CUP
    blinks); the left platter → `cursor_pick_step` (one vertex per
    `PULSES_PER_VERTEX` ≈ 14 pulses, wrapping; placed before `cursor_move`);
    SYNC records the vertex, OUT puts the cursor back at the record (the
    vertex it started from, or the last SYNC) and ends the pick; CUP during
    the pick does nothing (task 56; before, CUP ended it).
  - **Deck A, Snap menu** (task 44; Blender's Shift+S operators, run in
    the 3D View, `flash_ms` 1000): SYNC → `view3d.snap_cursor_to_selected`,
    CUP → `snap_cursor_to_active`, CUE → `snap_cursor_to_grid`, PLAY/PAUSE
    → `snap_cursor_to_center`; with SHIFT: `snap_selected_to_cursor`
    (`use_offset` false), `snap_selected_to_active`, `snap_selected_to_grid`,
    `snap_selected_to_cursor` (`use_offset` true). SYNC's Add menu close
    (`when` add_menu) stays before it. "Grid" is Blender's: the view's grid
    (1 m at the default grid scale).
  - **Deck C in Edit Mode** (task 32; bindings with `when` object_mode EDIT
    placed first): CUP → `extrude_start` (`mesh.extrude_region`, then the
    grab on axis `NORMAL`, the selection's mean world normal; CUP again →
    `grab_confirm`, the only button that still confirms; OUT goes back to
    the record, leaving the extruded geometry in place); CUE → `adjust_start` `mesh.inset` (thickness); PLAY →
    `adjust_start` `mesh.bevel` (offset; SHIFT + platter segments); SHIFT +
    CUP → `loopcut_start` (`mesh.loopcut` on the active/first selected
    edge; number_cuts); the same button again → `adjust_end`; SHIFT + CUE →
    `mesh.subdivide`, SHIFT + PLAY → `mesh.merge` CENTER (flash 2 s);
    the select mode moved to the right VINYL (task 46). While adjusting, the left platter
    → `adjust_change` main, SHIFT + platter → second.
  - **Deck B** (task 33): IN R/B → `props_toggle`, OUT R/B →
    `props_cancel` and the right platter → `props_step` (scaled by `step`)
    while the menu is open; IN lit (blinking while editing), OUT blinking.
  - **OUT** (task 36: two presses; task 48: on every deck — L/A, R/B, L/C,
    R/D — with `when` add_menu and props_menu false, after decks A/B's menu
    OUT bindings, so a menu keeps its OUT; one shared armed state) → `delete_arm` (first press; state
    `delete_armed`, the LED blinks 150/150 ms; disarmed after
    `DELETE_ARMED_S` (5 s), by any other key press of any deck
    (`blender_glue.on_event`, set as `Engine.on_event`; OUT presses and
    platter touches excepted; task 49), when the mode or the selection
    changes, or by `grab.end_tools` through
    `END_TOOLS_HOOKS`), then `delete_confirm` (second press) →
    `delete_selected`: `grab.end_tools()` first (a
    running grab must not hold deleted objects), then `object.delete`
    without confirmation (Edit Mode: `mesh.delete` by the select mode,
    task 27); `flash_ms` 2000.
  - **CUE D** (task 43): → `view3d.view_camera` (toggles the camera view);
    its LED is on while the camera view is on.
  - **VINYL MODE R/B and R/D**: see "VINYL MODE by side" above.
  - **Step scale** `step`: S1 VOL sets 0.01–0.10 m (1–10 cm), 0.01 until
    it moves. It sizes every platter step and the encoder's dolly.
  - **S2 VOL** (`value`, task 50) → `grid_set`: the viewport grid, 1 mm to
    10 m (`grid_sizes.SIZES`); untouched until the fader moves. It is the
    grid of the grid snapping (and of Blender's own grid snapping and
    Shift+S "to grid").
  - **PRESS TO ENTER encoder** (`NAVIGATION`): in camera view, turned
    right/left → `camera_move` `forward` ±1 × `step` (dolly); otherwise
    `view3d.zoom` `delta=1` (in) / `delta=-1` (out). Press: free (the
    camera view moved to CUE D in task 43).
  - **Deck C** (task 18; the right platter and decks A, B, D are free).
    One platter step = `step` metres per message, whatever the speed:
    - **SYNC records, OUT leaves** (task 56, replacing task 55's SYNC =
      confirm; Rafael 2026-11-28): with `grabbing` true, SYNC L/C →
      `grab_save` (before `sync_cycle`; task 57: its LED on only while
      `grab_changed`, and the binding blinks it 3 times — `flash_ms` 900,
      `flash_blink` [150, 150] — when it records): the
      grab goes on from the recorded position; OUT L/C with `tool_on` →
      `tool_out` (before the delete bindings; OUT blinks 200/200 ms while
      `tool_on`): back to the record (the start, or the last SYNC), the
      tool off. No number confirms any more;
    - **one tool at a time** (task 20, `grab.py`): SYNC (`sync_cycle`,
      state `sync_mode` off/on/blink), move (`move_start`), scale (RE,
      `tool_toggle` SCALE) and rotate (IN, `tool_toggle` ROTATE). Turning
      one on calls `grab.end_tools`: the others off, a running grab
      confirmed where it is (also a cursor grab of deck A). Scale/rotate stay armed after their grab (`scale_mode` /
      `rotate_mode`: `RUNNING` and `ARMED` LED on, blinking while the cage is on — Rafael 2026-11-21 — `OFF`) until the
      selection changes;
    - **cage** (task 21): RE/IN cycle tool on → + cage
      (`grab.cage_enable` sets `_armed["cage"]`) → off; the pivot of that
      tool's grabs is then one of 27 points of the selection's world-axis
      bounding box (`_cage_points`: centre, faces, edges, corners), drawn
      by a `SpaceView3D` draw handler; SHIFT + left platter → `cage_step` (one point per ~14 pulses: one turn = 27 points)
      (state `cage`); a change during a grab rebases it (`_rebase`);
    - **tip over** (tasks 29–31, 56): in a rotation, the 2nd press of the
      running axis's button → `rotate_snap_on` (state `grab_snap`, the
      number's LED blinks). In the 90° mode the mouse is ignored and the
      rotation goes back to its base — the start, or the last SYNC — at 0°
      (task 56, Rafael 2026-11-28: IN, 2, 2 leaves the object where it was;
      tasks 30–31 snapped to the nearest absolute multiple of 90°); the left
      platter → `rotate_tip`: every `PULSES_PER_TIP` (a quarter platter
      turn) exactly ±90° from there (`_take_tips`). Another number changes
      the axis keeping the 90° mode; a rotation's axis change goes back to
      the record (`_reset_to_saved`; Rafael 2026-11-22, task 31 had kept
      the turn). The 3rd press → `rotate_snap_off`: out of the 90° mode,
      the rotation goes on freely from where it is. (Task 29 used SHIFT +
      platter, found confusing.)
    - left platter: during a grab → `grab_push` (move: along the axis, free
      = view right; scale ×(1 ± step); rotate ± step × 100 degrees); SYNC
      on → up/down, blinking → right/left (`camera_move` in camera view,
      else `view_move`); SYNC off → nothing;
    - buttons 1–4 → free/X/Y/Z: in a rotation, the running axis's button →
      `rotate_snap_on` / `rotate_snap_off`; during a grab → `grab_axis` (the
      same axis: nothing); scale/rotate armed → `grab_start` of it; else
      `move_start`; each LED is on while `grab_axis` is its axis.
- `tools/` — hardware test scripts, run in the pinned Blender with the add-on
  disconnected (usage at the top of each):
  - `probe_echo.py` echoes every message back to the controller and logs it
    (deck switch notes are not echoed); optional `[seconds] [port]
    [--no-echo]` (multi-device task 1: another port name, log only, ms in
    the time column);
  - `probe_sysex.py` sends one SysEx message through WinMM's long-message
    calls, logs the answer and checks the device with a Device Inquiry.

  Named `probe_*`, not `*_test`, so pytest does not collect them.
- `tests/` — pytest:
  - `test_usb_names.py` (fix 0000fc: port choice by USB device, today's
    ports and the 2026-12-06 clash);
  - `test_profile.py`, `test_leds.py`, `test_engine.py`, `test_layers.py`
    `test_surface_view.py` (tasks 10, 13: labels, looks, values, deck
    sections following the layers, free and scale controls; direction task 5:
    the SMC-PAD's pad cells; task 6: the SMC-Mixer's layout) and
    `test_arduino.py` (multi-device task 1: the Arduino's profile on the
    probe's messages, debounce on a real bounce, accumulate, long press) and
    `test_smc_pad.py` (multi-device task 4: its profile on probed messages) and
    `test_winmm_sysex.py` (task 16: SysEx on a fake winmm.dll) and
    `test_smc_pad_state.py` (task 17: a fake SMC-PAD) and
    `test_smc_mixer.py` (task 5: its profile on probed messages) and
    `test_pads.py` (task 7: rules, gestures, looks; `fake_smc_pad.py` is the
    device, also used by the smoke test) and `test_shots.py` (epic direction,
    task 1: shots from markers, steps, start / end, loop, pulses; task 3: the
    crossfader's crossing) and `test_monitor_view.py` (task 4: the strip,
    camera line, thirds) are
    pure, with fakes; `test_oswindow.py` checks `outside_click` and the
    no-ops off Windows, `test_oswindow_nested.py` the nested-timer guard
    (fix 0000fd); `test_tour.py` the vertex walk (skipped without
    numpy); `test_grid_sizes.py` the S2 VOL size choice.
  - `data/modes_cue_leds.json` — test mapping: mode bindings plus mode LEDs
    on CUE A–D, so the LED path is tested.
  - `blender_smoke_direction.py` (epic direction, task 1; run by
    `test_blender_smoke.py::test_cutting_desk_in_blender`): the cutting desk's
    actions on a scene with three cameras — no cut without a camera in
    preparation, cuts from the SMC-PAD's pin and by name, an unbound marker
    rebound, delete armed / disarmed, steps, jogs, start / end here, the loop
    following the shot, the crossfader's cut (task 3), the cut monitor's camera
    line (task 4), labels, and every add-on timer skipping inside a Windows
    call (fix 0000fd). `blender_smoke.py` also checks the SMC-PAD window's
    pad 1 cell and status (direction task 5).
  - `test_blender_smoke.py` runs `blender_smoke.py` inside the pinned
    Blender 5.2.2 on G: (skipped if absent; `CONTROL_SURFACE_BLENDER`
    overrides the path). The smoke test:
    - registers the add-on and uses `data/modes_cue_leds.json`;
    - runs A/B/C on a cube and D on an armature with fake ports (D on a mesh
      must fail into `last_error`);
    - checks that unregister releases the ports and turns the LEDs off;
    - (task 2) connects the 4-Mix test mapping next to the Arduino: both act
      in one timer tick, the 4-Mix drives its LEDs, disconnecting it leaves
      the Arduino working, unregister closes both;
    - (tasks 10, 13) both mappings' sections build with a label per cell,
      the overlay has a line per device, `binding_label` names operators;
    - (task 6) the Arduino with the cube pinned keys the cube while a
      monkey is selected and active (selection unchanged), the pin survives
      a rename, cleared pins follow the selection, a deleted object counts as
      missing;
    - connects the Arduino mapping with fake ports: ENC 1 steps the frame
      (8 messages = 2 frames), BTN 1 keys the cube, ENC 3 sets SINE, its
      push EASE_IN;
    - checks the real WinMM's port listing and its "not found" error.
  - `windowed/` (task 47): `check_*.py` scripts run in a windowed Blender
    (some move the real mouse) and print JSON results; `run.sh` runs one or
    all and deletes the window position they leave. Not collected by
    pytest. Listed in `docs/testing.md`. `CHECK_TIMEOUT` (seconds, default
    150) for the long ones. The **validation round** (task 53):
    `check_all_bindings.py` (every binding: its `when` reached by recipes,
    the control sent, the binding that fired and the error recorded) and
    `check_all_add_items.py` (every Add menu item through the real path, its
    settings changed and closed); reports `all_bindings.md` /
    `all_add_items.md`.
  - **Windowed check:** the view operators, the view states and
    `camera_move` (including `forward`: along the view direction, lens
    unchanged) and `view_move` (exact metres along the view's up/right) need a window, so they are not in the suite. They were
    checked by hand in a windowed Blender 5.2.2 on 2026-11-20.
  - The smoke test connects with `intro=False`.

## Key facts / gotchas

- **Threads:** WinMM calls `MidiIn`'s callback on its own thread. The callback
  only puts the message on a queue. `bpy` is touched only from the timer, on
  the main thread (`blender_glue.py:1292`).
- **First match wins:** for one control event only one binding runs, so a
  binding with a `when` placed before one without acts as "if … otherwise"
  (e.g. CUE C: in Right view go Left, otherwise go Right).
- **Layers (deck switches, SHIFT) are followed by the add-on**, not read
  from the 4-Mix (Rafael, 2026-11-20: the host application keeps these
  states, as in the conboard):
  - a side's deck is known from the switch, or from the channel of any
    message from that side; until then it is `UNKNOWN`, and a `when` on it
    doesn't fire;
  - LEDs don't depend on it: every indicated LED is sent on every channel at
    Connect and again on each layer change, so the visible deck shows right;
  - the profile's layers are `deck_left` (A/C), `deck_right` (B/D),
    `shift_left` and `shift_right`.
- **Virtual DJ also only reads the deck switches** (its 2012 map has no
  SysEx and no init), so learning them is the usual way.
- **The decks cannot be forced from the computer:** the 4-Mix ignores
  `90 3A…3D` (with `7F`, with `00`, and as the pair it sends itself; tested
  2026-11-20, no LED change and no answer). The add-on only learns them.
  The flip-back seen in the echo test was not caused by the echo.
- **The 4-Mix changes a button's LED by itself on press/release** (seen
  2026-11-21: RE's LED went dark on a press that did not change the state).
  The engine forgets what it sent to a pressed/released button's LED, so the
  next tick sends it again (`LedDriver.forget`).
- **LEDs show state, not presses:** a button press only runs its binding.
  The LED changes because the state changed, so pressing Tab on the keyboard
  moves the blinking LED too (`engine.py:486`).
- **Two Blenders** (task 22): Windows MIDI Services makes the 4-Mix's ports
  multi-client (two opens of in and out succeeded on 2026-11-21), so two
  connected Blenders both acted and both drove the LEDs. The owner is the
  Blender focused last: `owner_is_me` (`blender_glue.py`) writes its pid to
  `%TEMP%/control_surface_owner.txt` when `GetForegroundWindow` belongs to
  it; `Session.tick` calls `Engine.set_active`. Inactive: layers, scales and
  knob gates followed, no binding runs, nothing is sent; on return every LED
  is resent. Injected ports (tests) are always active.
- **Crash diagnostics** (0.1.64): connecting turns on Python's
  `faulthandler` (`_fault_on`, all threads) into
  `%TEMP%\control_surface_fault.log`, off when the last device disconnects
  (`_fault_off`). Why: on 2026-11-29, with the 4-Mix and the Arduino
  connected in the opensew Blender, Blender crashed executing address 0x2B
  ~1.5 min after Connect all, with no Python stack in its crash file; the
  suspect is a WinMM callback thread (two devices at once is new in
  0.1.62). Found with Rafael the same day: the overlay's draw handler (it read
  Blender's state while the 4-Mix window was being built); fixed in 0.1.65
  by building the overlay in the timer (`surface_windows.refresh`). The
  faulthandler stays. 0.1.65 crashed again for Rafael, now
  with a Blender stack: `BLI_timer_execute` (Blender's loop over
  `bpy.app.timers`) reading 0xFFFFFFFFFFFFFFFF — the timer list changed
  under the loop. Reproduced once in 11 runs of `check_multi_device.py`.
  0.1.66 added `trace.py`; 0.1.78 crashed the same way (2026-12-06, deck B
  IN) and its trace showed the cause: `menu_window._settle` entered **inside
  its own** `oswindow.place` (`SetWindowPos` delivers Blender's window
  messages, and Blender runs its timers again inside the running one); the
  inner run returned None and freed the timer the outer loop still held.
  Fixed by `oswindow.not_nested` (fix 0000fd, bug
  `initiatives/bugs/epics/control-surface/tasks/3-timer-nested-in-windows-call-crash.md`);
  a skipped run is written to the trace as `skip nested …`.
- **Look-alike ports** (2026-12-06, fix 0000fc): the SMC-PAD and the
  SMC-Mixer are both USB 4353:4B4D (SINCO); Windows named both "SMC-PAD" and
  later "2 - SMC-PAD" / "3 - SMC-Mixer". The Mixer answers the SMC-PAD's
  globals read with a well-formed reply, so a SysEx answer cannot identify
  the device (neither answers the Device Inquiry). Connect picked the Mixer
  by name and the Mixer re-enumerated (Windows' remove/add sounds) while the
  real PAD stayed untouched. Profiles of devices that look alike carry
  `usb_product`.
- **Exclusive ports** (older Windows MIDI stack): a Windows MIDI port opens in one program at a time.
  Disconnect (or disabling the add-on, `blender_glue.py:1702`) releases it.
  While another program holds it, Connect reports "port in use".
- **`bpy.ops` from the timer makes no undo step** and does not register the
  operator (no Adjust Last Operation panel) unless called with its undo
  flag (`op(call, True, ...)`; probed 2026-11-23). With that flag, never
  give it an area from the timer: Blender lays out the panel there and then,
  and may crash with no GPU context (see `run_operator`). Blender's panel then
  belongs to the operator before, and changing it undoes the timer's work
  (task 52; open bug 1 in `initiatives/bugs/`).
- **Invoke-only operators:** some operators (e.g. `view3d.view_pan`) have no
  exec. Called with `EXEC_DEFAULT`, Blender only logs
  `Invalid operator call` and returns `{'CANCELLED'}`. Their bindings need
  `"call": "INVOKE_DEFAULT"`.
- **Operator failures** (e.g. Edit Mode with no active object, Pose Mode on
  a mesh) don't raise. They go to `Engine.last_error` and show in the panel.
- **`camera_move` makes no undo step** and inserts no keyframe; it moves the
  camera object directly.
- **Timers don't run in background mode** (`blender -b`). The smoke test calls
  `Session.tick()` itself.
- **Control ids:** the top row keeps the manual's names (`A`, `B`,
  `S1 PLAY`, `CUE A`, `NAVIGATION` / `NAVIGATION push` for the PRESS TO ENTER
  encoder).
  - Deck buttons are `<name> <side>/<deck>`, plus `+SHIFT` for the shifted
    note (note + 40H): e.g. `IN L/A`, `IN L/C+SHIFT`, `PLAY/PAUSE R/D`.
  - The deck comes from the MIDI channel (0x91 A, 0x92 B, 0x93 C, 0x94 D).
  - Deck switches are `DECK A/C to A`, `DECK A/C to C`, `DECK B/D to B` and
    `DECK B/D to D`.
- **The 4-Mix has internal state** (JSON `notes`; followed through the
  profile's `layers`):
  - the deck switch picks which channel a side's buttons send and listen on;
  - SHIFT, while held, makes deck buttons send note + 40H;
  - a `+SHIFT` control shares the LED of its unshifted button;
  - the top row has no SHIFT notes.
- **LEDs:** the top row's PLAY and CUE buttons, every deck button and the
  PEAK lights (manual; checked on the hardware on 2026-11-20 for the top row
  and all four decks), plus the encoder button `NAVIGATION push` (note 1F,
  only in the Virtual DJ map; not seen on the hardware, Rafael: consider it
  works). A–D, SHIFT and the deck switches have none.
- **Release:** a note-on with velocity 0 and a note-off (0x8n) both decode as
  `release` (`profile.py:112`, `profile.py:138`).
- **Platter resolution:** ~390 pulses per turn, every message ±1 whatever
  the speed (measured 2026-11-21, one counter-clockwise turn: 393 × `3F`,
  decoded `ccw` as expected).
- **Relative controls** (NAVIGATION, platters) send 40H − N (left, `ccw`) or
  40H + N (right, `cw`); N grows with speed, and the size of a step is not
  passed on.
- **Knob centre notes are not decoded** (the centre tap uses the CC value,
  not the note; the note seems to be `90 <the knob's CC number> 7F`): the knobs send a note when they pass
  their centre. `90 08 7F` (C FILTER) was seen in the echo test on
  2026-11-20; the others in the JSON's `unverified` come from the
  spreadsheet. The manual doesn't list them.
- **The 4-Mix answers SysEx:** the Universal Device Inquiry
  (`F0 7E 7F 06 01 F7`) gets `F0 7E 7F 06 02 00 20 79 20 0C 10 21 00 00 00 01
  F7` (manufacturer `00 20 79`, Hanpin Electron, per Wireshark's SysEx ID
  table). The add-on itself only sends and receives short messages.
- **CUE MIX and S4 VOL are noisy:** at rest they keep sending CC `1D` / `04`
  values jittering by ±1 (seen on 2026-11-20). Filter them before binding
  them.
- **Nothing reports positions:** knob CCs sent to the 4-Mix get no answer,
  and reconnecting the USB cable sends nothing, so knob and fader positions
  are unknown until they move. Eight manufacturer SysEx commands were
  ignored (listed in the profile `notes`).

## Touchpoints

- The manual's scans and Rafael's spreadsheet on G: (sources of the profile,
  not read at runtime).
- Blender 5.2.2 portable (`mocap-studio/DEPENDENCIES.md`); WinMM is part of
  Windows.
- `../conboard/boards/Dj4Mix.json` uses the same `b0/b1/b2` vocabulary
  (another repository; nothing is shared in code).
