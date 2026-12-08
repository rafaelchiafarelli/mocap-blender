## 8. Character map from MPFB: the VAVE6412's controllers and ranges

- **Status:** planned.
- **Depends on:** task 6 (the character is a pinned target). Data: the
  MPFB character of `mocap-studio/human-model` (armature + controllers).
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §5): the character
    map comes out of the procedural creation (MPFB): armature and
    controllers, fixed per character. A new controller is a design choice
    left to the artist.
  - Delivers: a character map file (format to agree; proposed JSON next to
    the `.blend`) listing **regions**, the **shapes** in each region and
    each shape's controllers (≤ 4) with their range **read from Blender**
    (shape key `slider_min/max`, custom property `soft_min/max`, bone
    limits), plus a builder that generates it from an MPFB character.
    Shape kinds: a *pose shape* (one value blends a whole pose; keys =
    L / R / both / mirrored) or a *group shape* (≤ 4 fine controllers; more
    than 4 = two shapes). Knob order inside a region: Audio2Face poses,
    then common faces, then controllers.
- **Open decisions (Rafael):** the file format and where it lives; which
  Audio2Face poses and common faces are in the first list.
- **Tests:** pytest on a small fixture armature: the builder lists the
  controllers and reads their ranges.
