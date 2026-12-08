## 3. Bring an action or a cache from another scene file

- **Status:** planned (2026-12-07).
- **Depends on:** tasks 1, 2.
- **Contract:**
  - Delivers: from the current scene file, pick another scene file and one
    of its actions (or caches), link or append it (Rafael's choice per use),
    and place it at the playhead as a strip on the selected object's NLA (a
    cache: a Mesh Sequence Cache modifier with its offset). Operations on the
    selected action strip for the controllers: step, trim, move, loop, as
    montage task 1 does for clips.
- **Tests:** headless Blender test with two fixture scene files.
