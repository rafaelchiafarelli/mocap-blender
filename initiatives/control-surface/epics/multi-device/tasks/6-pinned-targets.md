## 6. Pinned targets: a device acts on its own objects, not the selection

- **Status:** planned.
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
- **Open decisions (Rafael):** where a target is stored (an object custom
  property, a scene property, or the device list of task 2).
- **Tests:** pytest: an action with a pinned target leaves the selection
  and the mode unchanged; with no target, the current suite unchanged.
