## 2. The integrator file from the film's scene files

- **Status:** planned (2026-12-07). Needs Rafael's answer to design §8.1
  (files, names, folders) first.
- **Depends on:** task 1 (spike).
- **Contract:**
  - In: the film root (argument) and its scene files, laid out as Rafael
    decides (design §8.1).
  - Delivers a tool (Blender add-on operator and headless script) that
    creates or refreshes `<film-root>/…/integrator.blend`: links each scene
    file's scene, one meta strip per script scene in script order, the
    sequencer scene set for the Video Editing workspace. Refresh adds new
    scene files and never removes or moves Rafael's edits.
  - Writes only into the film root.
- **Tests:** pytest on the pure parts (scene file discovery, order); a
  headless Blender test on a fixture film of two tiny scene files.
