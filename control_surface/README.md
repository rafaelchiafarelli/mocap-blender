# control_surface — how it works today and where to change it

The DJ-Tech 4-Mix as an extension of Blender's interface: its controls run
Blender commands, its LEDs show Blender's state. The add-on code is described
file by file in [`CLAUDE.md`](CLAUDE.md); this page is the quick start for the
next change. State on 2026-12-06: version 0.1.79 in the code, branch `direction` (epic direction: deck D of the 4-Mix is the cutting desk — shots as camera markers, cut, start / end, loop, crossfader cut — plus the cut monitor window, the SMC-PAD and SMC-Mixer windows and the status lines; windowed checks pass, not yet tested on the devices; 0.1.79 = fix 0000fd, the BLI_timer_execute crash); before, 0.1.70 (the SMC-PAD: state and pads; 0.1.70 = 0.1.69 + fix 0000fc, ports chosen by USB device); before, 0.1.66 (the Arduino Micro's mapping of 2026-11-29; installed in the opensew Blender on G:), before: 0.1.61 installed in the portable
Blender on G:.

## Use it

1. Plug in the 4-Mix. Close any other program that uses it (VirtualDJ, a test
   script): a Windows MIDI port opens in one program at a time.
2. Open Blender with `G:\mocap-studio-downloads\review\2026-11-20\abrir_blender_5.2.2.bat`.
3. In the 3D View press N, open the **DJ-Tech** tab and click **Connect all**
   (or Connect in one controller's box; multi-device task 2). The 4-Mix's
   LEDs play the intro, about 1.3 s.
4. The panel shows:
   - the status;
   - `deck_left`/`deck_right` (`UNKNOWN` until a deck switch or any control
     on that side is used);
   - `shift_left`/`shift_right`;
   - the `step` size;
   - the last error.

**Two Blenders open:** Windows lets both connect to the 4-Mix at once
(tested 2026-11-21). The controller belongs to the Blender focused last;
the other one shows "Standby" in the panel, follows the decks/SHIFT/S1 VOL,
runs nothing and leaves the LEDs alone. Clicking its window hands the
controller over, and it resends all its LEDs.

## What the controls do now

All of this comes from [`mappings/blender_modes.json`](mappings/blender_modes.json).

| Control | Does | LED |
|---|---|---|
| S1 PLAY | Object Mode | blinks while in Object Mode |
| S2 PLAY | Edit Mode | blinks while in Edit Mode |
| A | toggles orthographic ↔ perspective (from camera view: ortho) | (no LED on A–D) |
| B | perspective projection | — |
| C | Frame All (Home) | — |
| D | Frame Selected (Numpad .) | — |
| CUE C | Right view; pressed again in Right → Left | on in Right, blinks in Left, off in any other view |
| CUE A | Front view; again → Back | on in Front, blinks in Back, off otherwise |
| CUE B | Top view; again → Bottom | on in Top, blinks in Bottom, off otherwise |
| CUE D | toggles the camera view | on while in camera view |
| C FILTER (after reaching its centre) | selects one object (and makes it active), see below | — |
| VINYL MODE, left side (deck A or C, any mode) | snapping (Blender's magnet, Shift+Tab): off → grid → geometry → off. Grid: a move lands on the viewport grid (S2 VOL; on the moving axes), a scale factor on multiples of 10 × `step`, the 3D cursor's platter walks the viewport grid. Geometry: the selection (or the 3D cursor with deck A's 1) snaps to the vertex, edge or face under the mouse (Blender's Snap With picks the point of the selection) While a grab runs, an orange marker shows it: a ring and VERTEX / EDGE / FACE on the target, a dot on the snapping point, or "snap: grid 50 cm" (the size) at the bottom left. Moving, the point that snaps is the one nearest the mouse on screen | on = grid, blinking = geometry |
| VINYL MODE, right side (deck B or D) | Edit Mode: select mode vertex → edge → face. Object Mode: toggles Preferences → Navigation → Orbit Around Selection | Edit: off / on / blinking. Object: blinks while Orbit Around Selection is on |
| Encoder (PRESS TO ENTER), turn | zoom in (right) / out (left); in camera view: dolly the camera forward/back by `step` | — |
| Encoder, press | nothing (the camera view moved to CUE D) | — |
| S1 VOL | sets `step`: 1 cm (bottom) to 10 cm (top); 1 cm until moved | — |
| S2 VOL | the viewport grid (every 3D View's grid scale): 1 mm (bottom) to 10 m (top), 1-2-5 steps; "grid: 50 cm" shows for 1.5 s; untouched until moved. The grid of grid snapping, Shift+S "to grid" and Blender's own snapping | — |
| SYNC (deck C), a move / scale / rotation running | records the position; the operation goes on from there (task 56) | on only once the mouse or the platter moved it away from the record; blinks 3 times when it records (task 57) |
| OUT (deck C), a tool on (a move / scale / rotation running, or RE / IN lit) | leaves and abandons: back to the last recorded position (the start if SYNC was not pressed), the tool off (task 56) | blinks while the tool is on |
| SYNC (deck C), nothing running | cycles off → on → blinking → off; sets what the left platter does; on turns the other tools off | on / blinking |
| Left platter, deck C, SYNC on | view up/down by `step`; in camera view: camera up/down | — |
| Left platter, deck C, SYNC blinking | view right/left by `step`; in camera view: camera right/left | — |
| RE (deck C) | scale on: the other tools off, a free scale starts at once (button 1 lit); scale off (a running scale is confirmed) | on while scale is on (running or armed); blinking while the cage is on |
| RE or IN, second press | turns the cage on (third press: tool off): a fixed point for the scale/rotation, drawn in the viewport with the selection's box | — |
| 1–4 (deck C), 2nd press in a rotation | 90° mode: the object goes back to where the rotation started (or the last SYNC) and turns from there — IN, 2, 2 leaves it where it was — the mouse is ignored, each quarter platter turn = exactly ±90°; another number keeps the 90° mode on its axis and goes back to the recorded position (the new axis starts from 0°); 3rd press: the 90° mode off, the rotation goes on freely from where it is (task 56) | the number blinks in 90° mode |
| SHIFT + left platter, deck C, cage on | steps through the box's 27 points (centre, faces, edges, corners); one platter turn (~390 pulses) = all 27 | — |
| IN (deck C) | rotation, the same logic as RE | on while rotation is on (running or armed); blinking while the cage is on |
| 1 / 2 / 3 / 4 (deck C) | move (or scale while RE is lit, rotate while IN is lit): free / X / Y / Z; a move turns the other tools off; the same button again does nothing (task 56: only SYNC records and OUT leaves); another one changes the axis | on while that grab runs |
| Left platter, deck C, during a grab | move: pushes by `step` along the axis (free: view right); scale: ×(1 ± `step`); rotate: ±1–10° (`step` × 100) | — |
| CUP (deck C) | Clear Location (Alt+G) | lit 2 s after it worked |
| CUE (deck C) | Clear Rotation (Alt+R) | lit 2 s after it worked |
| PLAY/PAUSE (deck C) | Clear Scale (Alt+S) | lit 2 s after it worked |
| SHIFT + CUP (deck C) | Apply Location (Ctrl+A) | lit 2 s after it worked |
| SHIFT + CUE (deck C) | Apply Rotation | lit 2 s after it worked |
| SHIFT + PLAY/PAUSE (deck C) | Apply Scale | lit 2 s after it worked |
| OUT (any deck, no menu open) | 1st press arms the delete (one state for the four decks: arm on one, delete on another); 2nd press deletes the selected objects (Edit Mode: vertices/edges/faces by the select mode). It disarms after 5 s, on any other key of any deck, on a change of selection or mode, or with another deck tool. A running grab is confirmed first | blinks fast while armed; lit 2 s after it deleted |
| IN (deck A) | opens the Add menu (Shift+A) in the 4-Mix window; on a submenu: enters it; on an item: adds it (at the 3D Cursor, with an undo step) and opens its settings at once (task 52: the operator's fields — Vertices, Radius… — as a Properties level; IN edit/keep, platter, OUT/SYNC close; the object is rebuilt on each change) | on while the menu or the settings are open |
| Left platter (deck A), menu open | moves through the items (~14 pulses per item) | — |
| OUT (deck A), menu open | short: one level back (at the top, closes); held 0.5 s: closes | blinks while the menu is open |
| SYNC (deck A), menu open | closes the menu from any level | on while the menu is open |
| 1 / 2 / 3 / 4 (deck A) | moves the 3D cursor like deck C moves an object (task 56): free (the mouse in the view plane) / X / Y / Z, the mouse and the left platter (`step`); during it another number changes the axis, the same one does nothing; CUP / CUE / PLAY or IN (the Add menu) end it where it is; nothing while the Add menu or the settings are open | on while that axis runs |
| SYNC (deck A), the 3D cursor moving (1–4, or the vertex pick) | records its position; the movement goes on (task 56) | on only once it is away from the record; blinks 3 times when it records (task 57) |
| OUT (deck A), the 3D cursor moving | leaves: the cursor back at the last recorded position (the start if SYNC was not pressed) | blinks while it moves |
| SYNC / CUP / CUE / PLAY (deck A) | Blender's Snap menu (Shift+S), the 3D cursor: to Selected / to Active / to Grid / to World Origin (SYNC closes the Add menu first while it is open) | lit 1 s after it worked |
| CUP (deck A) again while its LED is lit (3 s) | vertex pick: the left platter moves the 3D cursor from vertex to neighbouring vertex of the active mesh (~14 pulses each); SYNC records the vertex, OUT puts the cursor back at the recorded one and ends (task 56: CUP no longer ends it) | blinks while picking |
| SHIFT + SYNC / CUP / CUE / PLAY (deck A) | the selection: to Cursor / to Active / to Grid / to Cursor (Keep Offset) | lit 1 s after it worked |
| Right platter | nothing (free) | — |
| Deck switch | plays an animation on that deck's LEDs, then the LEDs show the state again | — |

## The Arduino Micro (global controls)

From [`mappings/arduino_micro.json`](mappings/arduino_micro.json) and
[`devices/arduino_micro.json`](devices/arduino_micro.json) (multi-device
task 1, probed 2026-11-29). No LEDs. Turn the encoders slowly: the board's
firmware loses pulses on fast spins (one step = 4 net messages).

| Control | Turn | Push / press |
|---|---|---|
| ENC 1 | one second of frames (the scene's fps) forward / back, kept between the start and end frames (`second_step`) | nothing |
| ENC 2 | to the next / previous marker; none that way → the end / start frame (`marker_step`) | interpolation of the keys Constant → Linear → Bézier → Constant (`interpolation_cycle`) |
| ENC 3 | pauses the playback if it runs, then one frame forward / back (`frame_step`) | a marker on the current frame, F_<frame>; none if one is there (`marker_add`) |
| BTN 1 | | Insert Keyframe of the selection (`anim.keyframe_insert`) |
| BTN 2 | | previous keyframe; quietly nothing without one (`keyframe_step` next false) |
| BTN 3 | | next keyframe; quietly nothing without one (`keyframe_step` next true) |
| BTN 4 | | X-Ray on / off (`view3d.toggle_xray`) |
| BTN 5 | | shading of the first 3D View: Wireframe → Solid → Material → Rendered → Wireframe (`shading_cycle`) |

## Where to change what

**A control's behaviour** lives in `mappings/blender_modes.json`, under
`bindings`. One entry per control event:

```json
{"control": "CUE C", "event": "press",
 "operator": "view3d.view_axis", "args": {"type": "RIGHT"},
 "when": {"view_axis": "LEFT"}}
```

- `control`: an id from [`devices/dj_tech_4mix.json`](devices/dj_tech_4mix.json),
  e.g. `S1 PLAY`, `CUE A`, `IN L/A`, `IN L/A+SHIFT`, `PLATTER L/C`,
  `NAVIGATION`, `S1 VOL`. The naming rules are in `CLAUDE.md` → Control ids.
- `event`: `press`, `release`, `cw` (turned right), `ccw` (turned left),
  `value` (an absolute knob/fader; action only, which gets `value=`).
- **What it runs:**
  - `operator`: any Blender operator, as in `bpy.ops.<operator>`, with its
    `args`. If Blender logs `Invalid operator call`, the operator only has an
    invoke: add `"call": "INVOKE_DEFAULT"`.
  - `action` instead of `operator`: one of the add-on's own actions,
    `camera_move` (`x`, `y`, `forward`, in metres), `view_move` (`x`, `y`,
    in metres), `view_projection` (`type`: `ORTHO`/`PERSP`) or
    `orbit_selection_toggle`.
  - Avoid `wm.context_set_enum` / `wm.context_toggle` on non-undo data
    (view, preferences): they work but always return `{'CANCELLED'}`, which
    shows as an error. Add an action instead.
- `when` (optional): every listed state must match. **The first matching
  binding wins** for one control event, so put the conditional one first and
  the "otherwise" one (without `when`) after it.
- `flash_ms` (optional): after the binding worked, the button's LED stays
  lit that long, then follows the indicators again (none → off).
- `scale` (optional): the name of a `scales` entry. It multiplies the numeric
  `args` (use `1`/`-1` as directions).

**States for `when` and indicators:**
- from Blender: `object_mode` (`OBJECT`, `EDIT`, `POSE`, …),
  `view_perspective` (`PERSP`, `ORTHO`, `CAMERA`), `view_axis` (`FRONT`,
  `BACK`, `RIGHT`, `LEFT`, `TOP`, `BOTTOM`, `NONE`), `orbit_selection`
  (`true`/`false`);
- from the controller: `deck_left` (`A`/`C`), `deck_right` (`B`/`D`),
  `shift_left`, `shift_right` (`true`/`false`);
- from the add-on: `sync_mode` (`off`, `on`, `blink`), `scale_mode` and
  `rotate_mode` (`OFF`, `ARMED`, `RUNNING`), `grabbing` (`true`/`false`), `grab_axis` (`NONE`,
  `FREE`, `X`, `Y`, `Z`), and every toggle.

**An LED** goes under `indicators`:

```json
{"control": "CUE A", "state": "object_mode", "equals": "EDIT",
 "led": "blink", "on_ms": 200, "off_ms": 200}
```

`led` is `on` or `blink`, and `when` is allowed. The first matching indicator
per physical LED wins; none → off. Only controls with an LED can have one; A–D
cannot.

**A size set by a fader** goes under `scales`:

```json
"step": {"control": "S1 VOL", "min": 0.01, "max": 0.10, "default": 0.01}
```

`default` holds until the fader moves, because the 4-Mix never reports a
position before that.

**Centre-tap knobs:** a knob with a centre detent gets `"center_tap": 64`
in the device profile (today the four FILTERs and the twelve EQ knobs). After Connect it is ignored
until it reaches the centre (value 64, or a turn that jumps over it); from
then on it works normally. This avoids a jump to an unknown position.

**C FILTER selects objects** (`select_by_knob`, Object Mode only):
- the list is the view layer's visible, selectable objects in Outliner
  order (collections depth first, child collections before objects, objects
  by name);
- each time the knob leaves its centre it anchors on the active selected
  object, or on nothing: CW then starts at the first object, CCW at the last;
- proportional: the travel from the centre to the end is split evenly over
  the objects on that side (few objects → several steps each; many → it
  jumps); the end (127 / 0) always lands on the last / first. A filter for
  the jitter around the centre may be needed later.
  The rule is `knob_select.pick`.

A binding with `"event": "value"` passes an absolute control's value to an
action as `value=`.

**The grab (buttons 1–4)** is the add-on's own (`grab.py`), not Blender's G:
the mouse moves/scales like G/S and the platter adds on top. Left click /
Enter = SYNC (records), right click / Esc = OUT (back to the record, ends). No snapping or typed values (use
G/S on the keyboard for that). Object Mode, every selected object, scale
around their median point.

**Cage** (like Blender's Scale Cage): each tool button cycles tool on →
tool + cage → off (no timing).
The fixed point is one of 27 points of the selection's world-axis bounding
box; e.g. the −X face centre + button 2 stretches only towards +X. Changing
the point during a scale/rotation goes on from where the objects are. The
cage lasts while its tool is on.

**Edit Mode tools on deck C** (task 32):

| Control (Edit Mode) | Does | LED |
|---|---|---|
| CUP | Extrude, then the add-on's grab along the selection's normal (mouse + platter); CUP again confirms, click / SYNC records, OUT goes back (the extruded geometry stays) | on during the extrude grab |
| CUE | Inset (1 cm); the platter adjusts the thickness; CUE again ends | on while adjusting |
| PLAY/PAUSE | Bevel (1 cm, 1 segment); platter = width, SHIFT + platter = segments; PLAY again ends | on while adjusting |
| SHIFT + CUP | Loop Cut across the ring of the active (or first selected) edge; platter = number of cuts; SHIFT + CUP again ends | blinks while adjusting |
| SHIFT + CUE | Subdivide | lit 2 s |
| SHIFT + PLAY/PAUSE | Merge at Center | lit 2 s |
| VINYL MODE, right side | select mode vertex → edge → face (the left VINYL is the snap) | off / on / blinking |

Adjusting re-runs the operator from a copy of the mesh taken before it ran
(Blender's undo cannot be called from the add-on's timer: it fails or
crashes); one re-run per timer tick at most.

**Edit Mode (mesh):** deck C's 1–4, RE, IN, the cage and the left platter
work on the selected vertices of every mesh in Edit Mode (pivot: their
median; cage: their box). OUT deletes vertices / edges / faces by the select
mode. CUP/CUE/PLAY and their SHIFT versions are the Edit Mode tools above; the
clear/apply commands stay in Object Mode.

**One tool at a time per deck:** SYNC, move (1–4), scale (RE) and rotate
(IN). Turning one on turns the others off and confirms a running grab where
it is (the deck A cursor grab too); OUT abandons it instead.

**Scale and rotate stay on** (RE/IN lit) after their grab ends (RE blinking), until RE is pressed or
the selection changes (another object, or none): then RE goes off.

**Toggles** (`toggles` in the mapping): a button that steps through values
on each press, usable in `when` and in indicators:

```json
"sync_c": {"control": "SYNC L/C", "values": ["off", "on", "blink"]}
```

**The Add menu (deck A)** works like the Properties menu (OUT back, held
OUT or SYNC close) and shows in the 4-Mix window with Shift+A's icons.
It is Blender's own: the add-on reads the menu
classes (`VIEW3D_MT_add`, or the mode's Shift+A menu: mesh in Edit Mode,
…) through a recording layout, so add-ons' items appear too. Items with
"..." open their usual dialog.

**The Properties menu (deck B)**, shown in the 4-Mix window (below):
IN opens it on the tabs of the Properties editor, in Blender's order and
only those the active object has, each tab's panels in Blender's
registration order, as the editor draws them (Render, Output, View Layer, Scene, World,
Collection, Object, Modifiers, Particles, Physics, Constraints, Object Data —
named Mesh / Camera / Light / … —, Material, Texture). IN enters a level,
runs an action, flips an on/off, or starts editing a number or a list; IN
again keeps the new value. The right platter moves through the rows, or
changes the edited value (each number by Blender's own increment for that
field — 1 mm for a lens, 0.01 for a roughness — times the S1 VOL factor
1–10; angles 1–10°; whole numbers and lists one per ~14 pulses). OUT (short), while
editing, puts the old value back; otherwise it goes one level back, and at
the top it closes. SYNC, or OUT held 0.5 s, closes from any level. IN on a
list value (e.g. Render Engine) opens its options; IN picks one. IN lit while
open (blinking while editing), OUT blinking and SYNC lit while open.
- Python-drawn tabs: the fields of Blender's own panels, read from their
  draw code; their buttons become actions (e.g. Physics › Cloth); their
  lists (vertex groups, UV maps, material slots, particle systems) pick the
  active item; their datablock pickers choose one (or New).
- Modifiers and Constraints: Blender's Add menu, each item's fields (from
  its RNA, since those panels are drawn in C), Apply / Delete.
- Material and World: "Surface: <shader>" lists the inputs of the shader
  plugged into the output (Base Color, Roughness, Strength, …).
- **The 4-Mix window** (task 42) follows the menus: it opens by itself when
  the Properties menu (deck B IN) or the Add menu (deck A IN) opens, and
  closes when both are closed (SYNC, OUT held, OUT at the top). It shows the
  current level with Blender's own widgets — icons, dropdowns, checkboxes,
  sliders, curve widgets — the cursor row in red, with no header: only the
  panel, as wide as it and as tall as the level (it resizes on every level;
  long levels scroll).
  - **mouse:** a click on a row works like IN; the fields (checkbox, slider,
    dropdown, curve) edit directly; ← is OUT and ✕ is SYNC;
  - **a click outside it** (on the viewport, another Blender window or
    another program) closes the menus like SYNC (an edit in progress is
    undone). The click also reaches what it landed on. Moving the mouse away
    or Alt+Tab does nothing.

  It stays on top of other programs while open, so it shows even when
  another program is in front of Blender (the controller still works then).

  Move it once where you want it: it reopens there (the position is kept in
  Blender's config folder, `control_surface_window.json`). The overlay on
  the viewport is drawn only if the window could not open.
- The real Properties editor follows: its tab changes, and the chosen
  modifier or constraint becomes active with its panel expanded.
- Value changes do not create undo steps.

**A new Blender state or action:** add a function to `STATES` or `ACTIONS` in
[`blender_glue.py`](blender_glue.py). The mapping is validated against those
names at Connect, so a typo fails there, not silently.

**The controller's bytes:** edit `devices/dj_tech_4mix.json` by hand (ids,
LEDs, layers). It records its sources and hardware findings in `notes`.

## Build, install, test

From WSL, in the repository root:

```bash
B=/mnt/g/mocap-studio-downloads/apps/blender/5.2.2/blender-5.2.2-windows-x64/blender.exe
pytest -q                                   # pure tests + the headless Blender smoke test
# bump version in control_surface/blender_manifest.toml, then:
"$B" --command extension build --source-dir "$(wslpath -w control_surface)" \
     --output-dir 'G:\mocap-studio-downloads\review\<date>'
"$B" --command extension install-file -r user_default -e 'G:\mocap-studio-downloads\review\<date>\control_surface-<version>.zip'
```

Blender must be restarted to load a reinstalled version.

- **Operators, view states and actions need a window:** a quick check is a
  script started with `blender.exe --factory-startup --python <script>` (no
  `-b`). It registers a `bpy.app.timers` callback that calls `blender_glue`
  functions, writes the result to a file and quits Blender. A window opens on
  Rafael's screen for a few seconds.
- **Hardware tests** (the add-on disconnected, nothing else holding the port):
  - [`tools/probe_echo.py`](tools/probe_echo.py) echoes every message back and
    logs it, which is how the LEDs were checked;
  - [`tools/probe_sysex.py`](tools/probe_sysex.py) sends one SysEx message and
    logs the answer, with a Device Inquiry as a health check.

  Usage is at the top of each file.

## Where the work lives (2026-11-22)

- **Working copy:** the `mocap-studio/mocap-blender` submodule (Rafael,
  2026-11-21). The old standalone clone `~/workspace/mocap-blender` stopped at
  task 26 and is superseded.
- **Branches:** one per task, `1-device-profile` … `47-documentation`,
  each built on the previous one and pushed; the last one contains all the
  work. `dev` holds the plan; `dj-tech` (epic) and `control-surface`
  (initiative) are pushed at `dev`. The chain's `tasks` branch exists only in
  the old clone (merged up to task 26): on the remote, `features` / `epics` /
  `tasks` belong to the on-hold MVP chain, so they are not pushed. Merging the
  tasks into `dj-tech` waits for the epic gate (Rafael's hardware check).
- **Superproject:** `mocap-studio`'s `dev` points at `47-documentation`
  (fix `fixes/0000f9/mocap-blender-control-surface-docs`, 2026-11-22).
- **Documentation:** [`docs/`](docs/README.md) (specification, usage,
  testing with the open test list, draw.io diagrams).
- **Rafael's reference:** [`acoes-4mix.md`](acoes-4mix.md), every control
  numbered, in Portuguese, Object/Edit columns; update it with every mapping
  change and copy it to the day's review folder on G:.
- **Review folders:** `G:\mocap-studio-downloads\review\2026-11-21\` and
  `…\2026-11-22\` hold the zips, screenshots and phone JPEGs.

## How to check without the hardware

The tests that matter run Blender with a window and feed the session MIDI
messages through `Session(midi_in=…, midi_out=…)` fakes and `Session.queue`
(see the task files 30–40): start Blender with `--enable-event-simulate` to
drive the mouse (`window.event_simulate`), and `bpy.ops.screen.screenshot`
for pictures. Crop the sidebar with ffmpeg for Rafael's phone. A survey that
runs every Properties panel's poll/draw through `props_menu` catches context
stand-in gaps (task 39).

## Known limits and open items

- **The decks cannot be set from the computer** (deck switch notes are
  ignored; VirtualDJ also only reads them). They are learned from the
  switches or from any control on that side.
- **Positions of knobs and faders are unknown until they move.** Centre-tap
  knobs wait for their centre; others (shape keys, MPFB sliders) would need
  pickup ("soft takeover") or relative changes. Not built yet.
- **Noisy knobs:** CUE MIX and S4 VOL jitter ±1 at rest. Filter them before
  binding them.
- **Key bounce:** the delete's second press could come from a bounce (Rafael:
  a problem for later).
- **Properties menu:** value changes make no undo step; node trees beyond
  the surface shader's own inputs are not listed.
- **4-Mix window:** its height is estimated from the rows (Blender does not
  report a panel's height), so a level can end with a little empty space;
  the sidebar keeps Blender's default width (Python cannot set it); the tab
  "4-Mix" stays on the right edge (a sidebar always shows its tab).
- **Grab/scale/rotate:** Object Mode and mesh Edit Mode only; no snapping or
  typed values (keyboard G/S/R keep them).
- **Adjust (Inset/Bevel/Loop Cut):** re-runs from a mesh copy, not
  Blender's undo (`ed.undo` from the timer crashed Blender); Ctrl+Z after an
  adjustment may not land where expected — to be checked by Rafael.
- **Not seen on the hardware yet:** the encoder LED (note 1F).
- **Open question:** does the 4-Mix pause its input for a few seconds after a
  manufacturer SysEx? A button-press test with `probe_sysex.py` would tell.
- **To define:** the right platter outside the Properties menu on deck B,
  deck D's SYNC and CUP (deck D is the cutting desk since 0.1.72, epic
  direction), and most of decks A and B.
- **Mapping file:** it lives inside the add-on, so changing it means rebuild
  and reinstall. An external file plus a Reload button is the next
  convenience.
