## 3. A scene file's shot breakdown as clips

- **Status:** planned (2026-12-07).
- **Depends on:** task 2; epic `control-surface/direction` (shots = markers
  bound to cameras, `control_surface/shots.py`).
- **Contract:**
  - In: a linked scene's markers bound to cameras (`shots.build`).
  - Delivers a command in the integrator: for a script scene's block, one
    scene strip per shot (scene, `scene_camera` = the shot's camera, the
    shot's frame range), placed in order inside the block. Run again: adds
    the shots that are new, leaves clips Rafael edited alone (a clip records
    the shot it came from).
- **Tests:** headless Blender test on the fixture film; pytest on the
  placement (pure).
