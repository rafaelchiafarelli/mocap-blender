## 6. Pinned targets: a device acts on its own objects, not the selection

- **Status:** done (2026-11-29, in the spike `spike-multi-device`, add-on 0.1.62).
- **Depends on:** task 2 (several sessions at once).
- **Contract:**
  - In: Rafael (2026-11-28, `../design-2026-11-28.md` §4): the SMC-PAD acts
    on objects stored in its pads and the VAVE6412 on one pinned character,
    **without selecting them**, so the character's Pose Mode never drops.
    Only the 4-Mix follows the selection.
  - Delivers:
    - A per-session **target**: none (follow the selection, the 4-Mix's
      behaviour today) or a list of pinned objects (by name, kept in the
      `.blend` so it survives a reload; a renamed or deleted object reports
      in the panel instead of failing).
    - Actions run against the target instead of `context.selected_objects`
      / `context.active_object` when a session has one (a context override,
      not a change of the selection or the mode).
    - Docs: `docs/specification.md` (targets), the add-on's `CLAUDE.md`.
- **Decided in the spike (2026-11-29):** a scene collection of object
  pointers per device (`Scene.control_surface_pins`): saved with the .blend,
  kept across renames, a deleted object shown and skipped. Set from the panel
  (Pin selection / clear) per device; any device can have pins, the 4-Mix has
  none by default. Rafael can still move them (e.g. into the SMC-PAD's pads,
  task 7).
- **Tests:** pytest: an action with a pinned target leaves the selection
  and the mode unchanged; with no target, the current suite unchanged.
- **As built:** `targets.py`; the session wraps its engine's operators and
  actions in `targets.acting_on(device)`; tested in the Blender smoke test
  (headless). The windowed check of the nested override (pins + the 3D View
  override of `run_operator`) is in the round at the end of the spike.
