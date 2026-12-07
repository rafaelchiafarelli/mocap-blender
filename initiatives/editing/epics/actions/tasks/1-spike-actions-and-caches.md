## 1. Spike: actions across files, action slots, caches

- **Status:** planned (2026-12-07).
- **Depends on:** nothing. Blender 5.2.2; test files made by the spike.
- **Contract:**
  - In: `../../../design-2026-12-07.md` §3.2, "To verify first".
  - Delivers a short report answering, each with a headless script:
    1. link vs append an action from another .blend, and put it as an NLA
       strip on another object at a frame (action slots in Blender 5.x);
    2. the same with the MPFB rig and a CMU walk
       (`mocap-studio/human-model/investigations/rig-danca/caminhada_cmu.py`);
    3. a simulated deformation as an Alembic or point cache read from a
       chosen frame in another file (Mesh Sequence Cache modifier offset).
- **Tests:** the spike's scripts, headless.
