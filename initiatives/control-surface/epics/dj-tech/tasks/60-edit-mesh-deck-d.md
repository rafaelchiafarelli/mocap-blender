## 60. Edit Mesh modeling tools on deck D

- **Status:** superseded (Rafael, 2026-12-06): deck D is the cutting desk
  (epic direction, task 2). If these tools are needed later they go to deck C
  with SHIFT, as a new task.
- **Depends on:** task 57.
- **Contract:**
  - In: Rafael (2026-11-28, `../../multi-device/design-2026-11-28.md` §3.2
    and §4: the 4-Mix takes modeling; this revises the 2026-11-23 note
    that the drawing tools likely went to a small controller). The D-list
    in `acoes-4mix.md` on `fixes/0000fa/acoes-ferramentas-desenho` (on origin).
  - Delivers on deck D, Edit Mode: Spin (live adjust, around the deck A
    cursor), Duplicate (straight into a grab), Extrude Along Normals /
    Individual, vertex Bevel, Offset Edge Slide, Grid Fill (live adjust);
    Bridge, Fill, Triangulate, Tris to Quads (one press, 2 s LED). Docs and
    version bump.
- **Open decision (Rafael):** which control gets which tool (the D-list on
  `fixes/0000fa/acoes-ferramentas-desenho` (on origin) is the starting point).
- **Tests:** pytest per binding; windowed check of each tool.
