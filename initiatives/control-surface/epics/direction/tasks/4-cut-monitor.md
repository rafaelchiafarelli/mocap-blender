## 4. Cut monitor window

- **Status:** planned (2026-12-06).
- **Depends on:** tasks 1 and 3; multi-device task 13 (window base).
- **Contract:**
  - In: `../design-2026-12-06.md` §4, mockup "Monitor de corte" in the canvas.
  - Delivers a separate Blender window (opened from the panel, reopens where
    it was) with two 3D Views locked to the on-air camera and the camera in
    preparation (`SpaceView3D.camera` + `use_local_camera`, camera view,
    overlays reduced), red / green frame and labels (camera, focal, f-stop,
    focus distance), thirds guides; under them a strip drawn with `gpu`/`blf`:
    one block per shot sized by its length, camera name, on-air shot marked,
    loop shown, playhead. Display only; follows changes made from any device,
    the keyboard or a script.
- **Open:** whether Python can split and size the window's areas reliably
  (the 4-Mix window needed Rafael to size it once and save the startup file);
  find out first, report before building around it.
- **Tests:** pytest on the strip's layout (pure); windowed check that both
  views follow their cameras after a cut.
