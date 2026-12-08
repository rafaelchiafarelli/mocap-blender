## 58. Mode switching: Pose and Edit Armature on S2 PLAY, a Mode menu on the encoder push

- **Status:** planned.
- **Depends on:** task 57.
- **Contract:**
  - In: Rafael (2026-11-28, `../../multi-device/design-2026-11-28.md` §3,
    "Mode switching"): S1 PLAY = Object, S2 PLAY = Edit; with an armature
    S2 PLAY = Pose and a second press = Edit Armature (like CUE A
    Front → Back). The encoder push (free today) opens a "Mode" menu (the
    4-Mix menu window, as Add / Properties) for Sculpt and the paint modes.
  - Delivers: `mappings/blender_modes.json` bindings and the Mode menu;
    S2 PLAY's LED for Pose / Edit Armature; docs (`acoes-4mix.md`,
    `docs/usage.md`), version bump.
- **Tests:** pytest: S2 PLAY with a mesh / an armature; the Mode menu
  lists the modes the active object allows. Hardware: Rafael's run.
