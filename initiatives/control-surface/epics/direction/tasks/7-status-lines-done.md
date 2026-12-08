## 7. Status lines in the 4-Mix and Arduino windows

- **Status:** done (2026-12-06), 0.1.77; windowed check and hardware run pending (Rafael).
- **Depends on:** tasks 1–3 (for the 4-Mix line); multi-device task 13.
- **Contract:**
  - In: `../design-2026-12-06.md` §4, mockups "DJ-Tech 4-Mix" and "Arduino
    Micro" in the canvas.
  - Delivers: in the 4-Mix window, deck D's section (comes from the mapping),
    a status line (on air, in preparation, shot n / N, frame and shot range,
    loop) and the crossfader cell; in the Arduino window, a state line
    (frame / playing, shading, X-Ray, interpolation, pinned objects or
    "selection"). Display only.
- **Tests:** pytest on the status text (pure); windowed check.
- **As built:** the 4-Mix mapping's `status` adds on air, preparing, shot,
  range and loop (`mappings/blender_modes.json`); the Arduino's adds x-ray and
  interpolation (`mappings/arduino_micro.json`); a CROSSFADER cell in the
  4-Mix's Mixer section (`devices/dj_tech_4mix.json`). Window headers come
  from `surface_view.head_lines` (at most six items a line, always "acts on:
  …", "selection" without pins); `surface_windows.layout_size` takes the
  number of header lines. The validation round (`check_all_bindings.py`)
  gets a `cut_armed` recipe (a cut to the scene camera, then 4 on deck D)
  so it reaches the delete confirm.
