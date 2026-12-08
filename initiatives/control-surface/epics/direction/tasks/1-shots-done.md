## 1. Shots: markers bound to cameras

- **Status:** done (2026-12-06, add-on 0.1.71).
- **Depends on:** nothing new (Blender 5.2.2 timeline markers).
- **Contract:**
  - In: `../design-2026-12-06.md` §2: a shot = a timeline marker bound to a
    camera; it runs to the next marker or the scene end.
  - Delivers a pure module `control_surface/shots.py` (no `bpy` in its logic,
    tested headless) and thin commands in `blender_glue.py`:
    - `shots(scene)` → ordered list (start, end, camera, marker);
      `current_shot(scene, frame)`;
    - `shot_step(±1)`: go to the previous / next shot's start;
    - `shot_start_here()` / `shot_end_here()`: move the current shot's marker /
      the next shot's marker to the current frame (never past a neighbour);
    - `cut_here(camera)`: a marker bound to `camera` at the current frame (an
      existing marker there is rebound, not duplicated);
    - `cut_delete_here()`: remove the marker that starts the current shot;
    - `shot_loop(on)`: the scene's preview range = the current shot, kept in
      step when the frame moves to another shot;
    - every command makes one undo step (bug control-surface/1 is about the
      others).
- **Out of scope:** controls (task 2), the crossfader (task 3), screens.
- **Tests:** pytest on `shots.py` with fake markers (order, current shot at the
  edges, start/end clamped by neighbours, cut on an existing marker, loop
  range); headless Blender smoke test of the commands.
- **As built:** the pure rules in `control_surface/shots.py`; the Blender
  commands in a new module `control_surface/cutting.py` (not in
  `blender_glue.py`, which only merges `cutting.ACTIONS` / `STATES` / `LABELS`,
  calls `cutting.follow()` from its timer and `cutting.on_event` from its own).
  `cut_here` with no camera uses the camera in preparation
  (`cutting.preview_camera`, task 3's rule), so task 2's key 3 works alone.
  Also `play_toggle`, `frame_jog` and `shot_jog` for deck D, and the states
  `shot`, `shot_range`, `on_air`, `preview_camera`, `shot_loop`, `cut_armed`.
  Tests: `tests/test_shots.py`, `tests/blender_smoke_direction.py`.

