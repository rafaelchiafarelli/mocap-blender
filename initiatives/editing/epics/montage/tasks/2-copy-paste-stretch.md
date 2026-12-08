## 2. Copy a stretch and paste it into another script scene

- **Status:** planned (2026-12-07).
- **Depends on:** task 1.
- **Contract:**
  - Delivers: mark a stretch (in / out on the edit), copy it (the clips in
    it, cut at the marks, with their channels), paste at the playhead inside
    any script scene's block (insert, pushing what follows; or overwrite:
    Rafael to choose). The pasted clips keep pointing at their own scene.
- **Open:** insert or overwrite as the default (design §8.4).
- **Tests:** headless Blender test: a stretch of scene A pasted inside scene
  B's block keeps its scene, camera and frames.
