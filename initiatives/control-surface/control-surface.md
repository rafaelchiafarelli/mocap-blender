# control-surface — mocap-blender

**Goal:** A MIDI control surface (first: the DJ-Tech 4-Mix) works as an
extension of Blender's interface. Its buttons run Blender actions, and its
LEDs show Blender's current state (steady or blinking), whatever changed that
state (the controller, the keyboard or a script).

**Scope:** A Blender extension (add-on) that talks MIDI directly through
Windows' own MIDI API (WinMM, via `ctypes`), a device profile per controller
(control names → MIDI bytes, LED addresses), and a mapping file ("de-para")
that binds controls to Blender operators and LEDs to Blender state.

**Out of scope:** Faders and knobs driving arbitrary properties (only the
MPFB human's sheet, epic `human`, and the pinned character's controllers on
the VAVE6412, epic `multi-device`, decided 2026-11-28), the
conboard as a MIDI hub (a separate conboard project), any Blender automation
beyond the mapping (Rafael, 2026-11-20: counterproductive given AI tools), and
platforms other than Windows.

**Decisions (Rafael, 2026-11-20):**
- Direct add-on, not through the conboard: fewer parts, one afternoon.
- WinMM via `ctypes`, no extra package: `python-rtmidi` 1.5.8 has no wheel for
  Blender 5.2.2's Python 3.13, and WinMM needs nothing installed (checked
  inside Blender 5.2.2 on 2026-11-20).
- The add-on lives in this repository.

**Decision (Rafael, 2026-11-23):** a **Human Mode** of the control surface
for the MPFB human of `mocap-studio/human-model`: offered only when the
plain human is selected (Blender's own mode list can't be extended by an
add-on), S3 PLAY enters it, and the controller gets its own mapping that
shapes the character from its sheet: phenotype (age, ancestry, gender),
height and weight, the sewing measures, then silhouette, biotype and body
fat (`mocap-studio` initiative `body-type-selection`). Not the rig or the
face; fine details stay on the mouse. Plan only for now: the design tools
of epic dj-tech come first. Epic `human`.

**Decision (Rafael, 2026-11-23):** more controllers are coming, so the
add-on drives several at once, each with its own profile and mapping; the
Arduino Micro MIDI board is the second device and the integration test is
run with it and the 4-Mix. Epic `multi-device`.

**Decision (Rafael, 2026-11-23): which controller does what.** The 4-Mix
stays on the desk for big, rare actions (modes, views, the Add and
Properties menus, snapping, delete, apply, creating characters); the small
controllers, held in the hand, take the regular work on the object at hand
(the drawing tools, fine adjustment, keys). So the drawing tools likely go to
a small controller, not deck D, and epic `multi-device` comes before them.

**Decision (Rafael, 2026-11-28): four controllers, one role each**
(`epics/multi-device/design-2026-11-28.md` §4; revises the 2026-11-23
decision above). The **DJ-Tech 4-Mix** on the desk: big objects and one-off
actions — modes, views, **modeling**, the Add and Properties menus (so the
modeling tools go to deck D, dj-tech task 60). The **M-VAVE VAVE6412**: the
character's movement. The **M-VAVE SMC-PAD**: the scene's objects. The
**Arduino Micro**: global controls (no LEDs). The hand-held devices act on
pinned targets, not the selection; only the 4-Mix follows the selection. No
device depends on another's state.

**Initiative gate** (revised 2026-11-20, because A–D have no LED): with the
4-Mix plugged into the Windows PC, Rafael uses the bundled mapping in Blender
5.2.2. S1/S2 PLAY change the mode, and their LED blinks for the current mode,
also when the mode is changed from the keyboard. The platters and the encoder
move the view and the camera.

Added 2026-11-20 by Claude, at Rafael's request.

**Decision (Rafael, 2026-12-06):** Rafael's work is staging, composition and
story, not modeling, so the controllers get the director's actions without
losing what was built: shots are timeline markers bound to cameras, deck D of
the 4-Mix becomes the cutting desk (the crossfader cuts to the SMC-PAD's
camera), and every device gets its support window, built in parallel. Epic
`direction`, design `epics/direction/design-2026-12-06.md`.

**Decision (Rafael, 2026-12-06/07, after the deck D hardware test):** the
director edits offline, non-linearly, at two levels (film clips in an
integrator file's Video Sequencer, action strips in each scene file's NLA),
initiative `editing`. On the controllers: D FILTER selects the camera, 1–4
are four cameras, selecting deck D opens the cut monitor, S3 PLAY enters the
editing mode; the platter stays; the crossfader has no priority. Epic
`editing-desk`; design `../editing/design-2026-12-07.md`.
