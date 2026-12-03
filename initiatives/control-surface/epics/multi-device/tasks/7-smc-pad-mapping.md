## 7. SMC-PAD mapping: the scene's objects

- **Status:** planned; waits for task 17. To revise before starting (2026-12-03): PAD BANK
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
