## 7. Status lines in the 4-Mix and Arduino windows

- **Status:** planned (2026-12-06).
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
