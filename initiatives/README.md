# Initiatives

The full process (initiative → epic → task → contract, branch chain, per-task
loop, stop-and-ask rules) lives in the **mocap-workflow** skill
(`.claude/skills/mocap-workflow/SKILL.md`). Read it before anything else.

Rules specific to this repository:

- **Layout:** `initiatives/<initiative>/epics/<epic>/tasks/<n>-<task>.md`.
  The number is the implementation order, and the file name is the branch name.
- **Done marker:** `-done` suffix on the **file name** (`git mv` in a separate
  commit, right after the implementation commit). Never a status line.
- **Order between epics:** in `initiatives/<initiative>/epics/README.md`.
- **Order between repositories:** in `mocap-studio/HANDOFF.md`.
- **Test suite:** `pytest` at the root (Python repositories) or
  `pio test -e native` (mocap-sync-fw). "Not broken" = green suite.
- **Contracts between repositories** only through the `mocap-contracts` package
  and the session folder layout. Never import code from another mocap repository.
  A change that crosses repositories starts in `mocap-contracts`.

## Index

| Initiative | Status |
|---|---|
| [baseline](baseline/baseline.md) | Planned — not started |
| [integration](integration/integration.md) | Planned — not started |
| [mvp](mvp/mvp.md) | On hold until the human model exists (Rafael, 2026-11-03): the MVP's Blender half; tasks done |
| [control-surface](control-surface/control-surface.md) | In progress (2026-11-20): DJ-Tech 4-Mix as a Blender interface extension |
| [environments](environments/environments.md) | Proposed — free library-and-rules set building for a free camera; not scoped, nothing tested |
| [editing](editing/editing.md) | Planned (2026-12-07): a film of several Blender files plus an integrator, edited non-linearly (Video Sequencer clips, NLA action strips) |
| [bugs](bugs/bugs.md) | Recorded bugs, fixed when they get in the way |

Study behind `integration` and `environments`, not a plan yet: [methodology_study.md](methodology_study.md).
