## 7. SMC-PAD mapping: the scene's objects

- **Status:** in progress (2026-12-03, branch `7-smc-pad-pads`, 0.1.69; 0.1.70 with fix 0000fc, 2026-12-06): pads built and tested on a fake device; open: Rafael's run on the SMC-PAD. Task 17 done. **Split (2026-12-03): this task = the pads of banks 1–6; knobs = task 18; modifiers bank = task 19.** To revise before starting (2026-12-03): PAD BANK
  and KNOB BANK send no message (the notes / CCs change instead), five buttons send (◀ ▶ PLAY PAUSE REC).
- **Depends on:** tasks 4 (profile, done over USB), 6 (pinned targets, done) and 17 (device state: colours, knob mode, bank).
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §6).
  - Delivers `mappings/m_vave_smc_pad.json` and the actions it needs:
    - **Pads** (16 per page, PAD BANK = page): tap = the pad's object
      becomes the SMC target (not selected); hold = store the selected
      object in the pad; two pads held = the knobs act on both; double tap
      on a camera = active scene camera. Colour = type (camera blue, light
      yellow, prop white), brighter = target, blinking = keyframe on this
      frame, off = empty (if the probe shows the pads take colours from
      the computer).
    - **Knobs** (KNOB BANK = layout by target type): Transform (X, Y, Z,
      rot Z / X / Y, scale, step) · Camera (focal, focus, f-stop, dolly,
      shift X / Y, clip) · Light (power, temperature / colour, size, spot
      angle, blend). Knob 8 = the SMC's own step (decision D3, task 2).
    - **Buttons**: PAD BANK, KNOB BANK, ◀ / ▶ = frame −1 / +1, Keyframe of
      the target.
    - Docs: `README.md`, `docs/specification.md`, `acoes-4mix.md` (an
      SMC-PAD table), version bump.
- **Added (Rafael, 2026-12-03):** pads of the other banks can be indicators or
  general modifiers (e.g. wireframe on / off); some knobs keep the same function
  in both knob banks (his example: OUT).
- **Open decisions (Rafael):**
  - Pages generated from the scene's collections (like the character map
    from MPFB, task 8) or filled by hand only?
  - Does selecting an object light its pad only, or also change the target?
  - Camera switching here or on the 4-Mix?
- **Later, not here:** pad pressure (e.g. a light's intensity live).
- **Tests:** pytest: the mapping validates; tap / hold / double tap decode;
  knobs change the target, not the selection. Hardware: Rafael's run.

### Decided (Rafael, 2026-12-03)

- The banks table below; a tap sets the **target only**, never the selection;
  cameras are switched **here** (double tap).
- **He will change these rules while modeling**, as he learns what he needs. So the
  rules are data: what each bank does, the colours, and what tap / hold /
  double tap do live in `mappings/m_vave_smc_pad.json`, checked at Connect with
  a clear error, and changing them needs no code (a new *kind* of action does).
  `acoes-smc-pad.md` (Portuguese) lists the rules in force, kept in step.

### Proposal (2026-12-03; decided above where it says so)

**What the device imposes:** 8 presets × 8 banks × 16 pads. The preset and the
bank are changed on the device (SHIFT + pads, PAD BANK) and the add-on reads
them 4 times a second. Pad colours are written by the add-on (RGB, blink).
PAD BANK, KNOB BANK, SHIFT and NOTE REPEAT send nothing. Holding SHIFT is not
seen, so it can't be a modifier. The five buttons that send are ◀ ▶ PLAY PAUSE
REC, whose lights did not answer.

- **A pad is recognised by note + preset + bank.** Bank 8 repeats bank 4's
  notes (factory) and preset 2 differs, so the add-on compares the note with
  the 16 slots on screen. Within 250 ms of a bank change a press could be
  read in the old bank: presses wait for a fresh read when unsure.
- **Preset 1 = the scene; presets 2–8 stay free** for later (another scene set,
  a character, a lighting session).
- **Banks of preset 1:**

  | Bank | Role | Pad |
  |---|---|---|
  | 1 | objects | tap = target, hold = store the selected object |
  | 2 | cameras | tap = target, double tap = the scene's camera |
  | 3 | lights | tap = target, hold = store |
  | 4–6 | more objects (pages) | as bank 1 |
  | 7 | modifiers | wireframe, X-Ray, overlays, snap, Local View, shading, … one each, lit while on |
  | 8 | free | its notes repeat bank 4's |

- **Colours:** off = empty; blue camera, yellow light, white object; brighter =
  target; blinking = keyframe on this frame; dim red = the stored object is
  gone; modifiers green on, dim off.
- **Two pads held:** both are targets. **Selecting in Blender** lights that
  object's pad but does not change the target.
- **Filling:** by hand (hold). A "fill from the collection" button in the panel
  can come later. Stored with the .blend as pins (task 6).
- **Knobs** (all relative, continuous, 24 to 53 messages a movement, so steps
  need `accumulate`):

  | | Bank 1 | Bank 2 |
  |---|---|---|
  | 1–3 | X Y Z | the target's type: camera focal, focus, f-stop; light power, colour, size |
  | 4–6 | rotation Z X Y | camera shift X, Y, dolly; light spot angle, blend |
  | 7 | scale | scale |
  | 8 | step | step |

  Knobs 7 and 8 keep the same function in both banks. Rafael's "like OUT" is
  a control not placed yet: see question 4.
- **Buttons:** ◀ / ▶ = frame −1 / +1; PLAY = play / pause; PAUSE = undo of the
  knobs' change (the value when the target was chosen); REC = keyframe of the
  target.

**Work, one task each:** (a) pads: objects, target, colours; (b) knobs; (c)
modifiers bank. Each is usable alone, and (a) comes first.

**Still open (tasks 18, 19):** 4. what is OUT on a
knob: leave the tool, go back to the value before, something else? 5. the modifiers
of bank 7; 6. PAUSE and PLAY as above?

## Hardware run 2026-12-06 (0.1.70, Rafael) — rules to revise before going on

- Step 1 (hold 0.5 s stores) worked. Step 2 "did not work": the log shows the
  taps arrived (bank 5, note 68); tap only sets the controller's target
  ("acts on"), it does not select, which is not what Rafael expects.
- Rafael: **hold 0.5 s makes no sense; one tap should already select.**
  Proposed (not yet answered): tap on an empty pad stores the selection, tap on
  a full pad selects its object, REC held + tap replaces / empties, double tap
  on a camera = scene camera.
- Stored look: weak steady white is fine for now; **weak blinking is more
  interesting**. Open: blinking means "keyframe on this frame" today, so the
  keyframe needs another sign.
- **Banks must not be the operator's job** (too much to remember). Proposed:
  no roles per bank, the colour tells the kind, the add-on keeps the bank
  (writing the pad bank from the host is untested), ◀ ▶ as pages if ever
  needed.
- Rafael asked about the "actions panel": probably the floating window per
  device (task 13; the SMC-PAD has a mockup but no layout and no task). To
  confirm with him.
