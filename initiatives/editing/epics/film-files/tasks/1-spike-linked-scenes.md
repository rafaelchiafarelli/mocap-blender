## 1. Spike: linked scenes and scene strips in Blender 5.2.2

- **Status:** planned (2026-12-07).
- **Depends on:** nothing. Blender 5.2.2 on G: (portable). Two small test
  .blend files made by the spike itself (a cube, two cameras, keys), never a
  film's files.
- **Contract:**
  - In: `../../../design-2026-12-07.md` §3.1, "To verify first".
  - Delivers a short report (`spike-2026-12-xx.md` in this epic) answering,
    each with a headless script that proves it:
    1. a scene linked from another .blend can be a scene strip; its camera
       override (`scene_camera`) can be a linked camera;
    2. after the source file changes and is saved, the integrator shows the
       change on reload;
    3. meta strips: make one per script scene, open / close, copy a strip
       from one and paste it into another (Python, no UI);
    4. the Video Editing workspace's sequencer scene (5.x) vs the active
       scene: which one the integrator should use;
    5. preview speed of a scene strip with an MPFB character and a captured
       walk (frames per second in the sequencer preview, Solid vs Material);
    6. proxies: whether a scene strip can show a rendered video in its place
       and keep its scene, or how to swap.
- **Open:** if any of 1–3 fails, stop and report: the integrator model of the
  design changes.
- **Tests:** the spike's scripts run headless in the pinned Blender; the
  report lists the commands.
