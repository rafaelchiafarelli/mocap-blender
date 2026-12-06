## 8. Fixes from the first windowed run

- **Status:** done (2026-12-06), 0.1.78.
- **Why:** the first run of the windowed checks after tasks 1–7 (Rafael let
  them run, 2026-12-06) showed:
  - the cut monitor put the camera on air on the **right** (design: left);
  - the Arduino window's header cut "interpolation" (wrapped by item count,
    not width);
  - the validation round reached every deck D binding but six only refused
    (no shot, no camera in preparation in its reset scene).
- **As built:**
  - `cut_monitor._sides` orders the two views by x one tick after the split
    (right after `area_split` they report the same x);
    `check_cut_monitor.py` asserts on air is left of in preparation.
  - `surface_view.head_lines(..., max_chars)` wraps by width too;
    `surface_windows.refresh` passes the window width over `HEAD_CHAR_W`.
  - `check_all_bindings.py` `_cut_scene`: a shot and a pinned camera for
    deck D and the crossfader; markers, pin and loop cleared at every reset.
- **Result:** `check_cut_monitor.py` and `check_multi_device.py` OK; the
  validation round 150 / 150 OK (4-Mix) and 13 / 13 (Arduino).
- **Not run:** the hardware (deck D, crossfader, SMC-PAD / SMC-Mixer windows
  with the devices connected).
