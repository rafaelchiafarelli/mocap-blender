## 1. Clip operations the controllers call

- **Status:** planned (2026-12-07).
- **Depends on:** film-files task 2 (the integrator), task 1 (spike).
- **Contract:**
  - Delivers actions (registered like `cutting.ACTIONS`, epic direction):
    step to the previous / next clip, trim the selected clip's start / end to
    the playhead, move the selected clip by frames, loop the current clip
    (preview range), set the selected clip's camera, cut to a camera at the
    playhead (split the clip there, the new part shows the camera); states
    for LEDs and windows (clip n / N, range, camera, loop). Each change one
    undo step.
- **Tests:** pytest on the pure rules (as `shots.py`); headless Blender
  test on the fixture film.
