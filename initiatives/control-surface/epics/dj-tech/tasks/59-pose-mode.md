## 59. Pose Mode on the 4-Mix

- **Status:** planned; Rafael's first priority among the per-mode work.
- **Depends on:** task 58 (entering Pose from S2 PLAY).
- **Contract:**
  - In: Rafael (2026-11-28, `../../multi-device/design-2026-11-28.md` §3.1).
  - Delivers (templates T1–T5 of the design file):
    - Deck C moves / rotates / scales the selected bones (`grab.py`; check
      it with bones first — if it needs more than a context change, flag).
    - CUP / CUE / PLAY = Clear Location / Rotation / Scale of the bone
      (`when.object_mode: POSE`).
    - C FILTER picks a bone in hierarchy order; CUP twice walks
      parent ↔ child (as `knob_select.py`).
    - Deck B Properties: Bone and Bone Constraints tabs.
    - SHIFT + CUP = Insert Keyframe; SHIFT + CUE / PLAY = Copy / Paste
      flipped; OUT armed = Clear User Transforms; right VINYL = pose
      X-mirror.
    - Docs: `acoes-4mix.md` (a Pose table), `docs/usage.md`, version bump.
- **Open decision (Rafael):** split it if the bone grab needs its own work.
- **Tests:** pytest per binding; windowed check with an MPFB armature.
