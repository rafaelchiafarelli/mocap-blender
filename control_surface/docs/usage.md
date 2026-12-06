# control_surface — usage

For the person at the controller. What every button does is in
[`../acoes-4mix.md`](../acoes-4mix.md) (Portuguese, numbered, Object/Edit
columns) and in the table of [`../README.md`](../README.md).

## Install or update

From WSL, in the `mocap-blender` repository root:

```bash
B=/mnt/g/mocap-studio-downloads/apps/blender/5.2.2/blender-5.2.2-windows-x64/blender.exe
"$B" --command extension build --source-dir "$(wslpath -w control_surface)" \
     --output-dir 'G:\mocap-studio-downloads\review\<date>'
"$B" --command extension install-file -r user_default -e 'G:\mocap-studio-downloads\review\<date>\control_surface-<version>.zip'
```

Restart Blender after installing. The add-on lives only in the portable
Blender on G: (open it with `G:\mocap-studio-downloads\review\2026-11-20\abrir_blender_5.2.2.bat`).

## Connect

1. Plug the controllers in by USB (the 4-Mix, the Arduino Micro board).
2. In the 3D View press **N**, open the **DJ-Tech** tab. It has a box per
   controller; click **Connect all** (every plugged-in one) or a box's
   **Connect**. The 4-Mix's LEDs play the intro (~1.3 s); the Arduino has
   no LEDs.
3. Each box shows its status, the 4-Mix's decks (`UNKNOWN` until a deck
   switch or a control on that side is used), SHIFT, the tools, `step` and
   the last error.
4. A box's ✕ (or **Disconnect all**, or closing Blender) releases its ports
   and turns its LEDs off; the other controllers go on.

**Pinned targets:** in a controller's box, the pin button stores the selected
objects as that controller's targets ("acts on: Cube"); from then on it acts
on them whatever is selected (e.g. the Arduino keys a character while you
select something else). ✕ next to it clears them: it follows the selection
again. The pins are saved with the .blend.

**What each controller does now:** the 3D View shows a status line per
controller at the bottom right (turn it off with "Overlay in the 3D View"
in the panel). The window button in a controller's box opens a floating
window laid out like the device, with every control, what it does now and
its light; it follows modes, menus and deck switches. Move it where you
like: the position is kept.

Two Blenders can be connected at once: per controller, the one focused last
owns it; the other shows "Standby" in that box and does nothing with it until
its window is clicked.

## Daily use, in short

- **Top row**: S1/S2 PLAY = Object/Edit Mode; A–D = projection and framing;
  CUE A/B/C = Front/Top/Right views (again: the opposite side); CUE D = camera
  view; the encoder zooms (camera view: dolly); S1 VOL sets `step`
  (1–10 cm) for every platter move; S2 VOL sets Blender's grid (1 mm–10 m),
  the grid that grid snapping lands on.
- **Deck C (left)**: 1–4 move free/X/Y/Z, RE scale, IN rotate, SYNC moves the
  view; the left platter pushes by `step`. While a move, scale or rotation
  runs, **SYNC records** the position (the operation goes on) and **OUT
  leaves**: back to the last recorded position (the start if none), the tool
  off; OUT blinks while a tool is on. In a rotation the same number again
  turns the 90° mode on (back to the start or the last SYNC, then ±90° per
  quarter platter turn) and a third time off; in a move or scale it does
  nothing. CUP/CUE/PLAY clear (Object) or extrude/inset/bevel (Edit).
- **OUT, any deck, no menu or tool on**: twice deletes the selection (the first press
  arms it and every OUT blinks; 5 s or any other key disarms it).
- **Deck A (left)**: IN opens the Add menu (an added object's settings open
  right after: platter, IN to edit, OUT/SYNC to close); 1–4 move the 3D
  cursor like deck C moves an object (free with the mouse / X / Y / Z, mouse +
  platter), SYNC records, OUT goes back to the record; CUP, CUE or PLAY/PAUSE
  end the move where it is. With the cursor still, SYNC/CUP/CUE/PLAY
  are the Snap menu (alone: the cursor, with SHIFT: the selection). CUP twice
  (the second while CUP is lit, 3 s) = vertex pick: the platter walks the active object's
  vertices; SYNC records one, OUT goes back to the recorded one and ends.
- **Deck B (right)**: IN opens the Properties menu; the right platter moves
  the rows or the value; IN enters/keeps, OUT back/undo, SYNC closes.
- **VINYL left (A or C)**: snapping off → grid (lit) → geometry (blinking).
  **VINYL right (B or D)**: Edit Mode vertex → edge → face; Object Mode:
  Orbit Around Selection.

## The 4-Mix window

It opens by itself with the Add or the Properties menu and closes with them.
Drag it once where you want it: it reopens there. Click a row = IN; the
fields work with the mouse; ← = OUT; ✕ = SYNC. A click anywhere outside it
closes the menus like SYNC; moving the mouse away or Alt+Tab does not.

## Debugging a problem

1. DJ-Tech panel → click **Debug log: off**; it becomes **Debug log: ON (click to stop)**.
2. Reproduce the problem; note the time and what you pressed.
3. Click it again to stop.
4. The log is `%TEMP%\control_surface_midi.log`
   (`C:\Users\<you>\AppData\Local\Temp\`). Each line:
   `<ms since Connect>  IN|OUT|STATE  <b0 b1 b2>  <control event>`; STATE
   lines show `owner`, `sync`, `scale`, `rotate`, `cage`, `grab` and the
   layers whenever they change. Send the file (or the part around the
   problem) with what you expected.
5. The last error also shows at the bottom of the DJ-Tech panel; Blender's
   console (Window → Toggle System Console) shows Python errors.

## Troubleshooting

- **Blender crashed while connected:** send `%TEMP%\control_surface_fault.log`
  (every thread's Python stack at the crash, written since 0.1.64),
  `%TEMP%\control_surface_trace.log` (since 0.1.66: the add-on's timers and
  window calls, the last lines show what ran last) and Blender's
  `<file>.crash.txt`.

| Symptom | Likely cause |
|---|---|
| "not found" on Connect | the device is not plugged in, or its port name changed (`port_name_contains` in the profile) |
| "no port of the USB device …" on Connect | a port has the name but belongs to another USB device (the SMC-PAD and the SMC-Mixer look alike to Windows); the message lists each port and its USB device |
| "port in use" | another program holds the port (VirtualDJ, a probe script) on the old Windows MIDI stack |
| Nothing happens, panel says Standby | another Blender owns the controller: click this Blender's window |
| A knob does nothing after Connect | centre-tap knobs (FILTER, EQ) wait until they pass their centre |
| A fader's value is wrong at first | faders report nothing until moved: move it once |
| The deck shows UNKNOWN | press the deck switch or any control on that side |
| The 4-Mix window does not open | the console shows "control_surface: 4-Mix window: …"; the menu is then drawn on the viewport |
