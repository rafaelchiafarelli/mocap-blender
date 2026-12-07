# editing — epics (execution order)

1. **film-files** — the spike on linked scenes and scene strips in Blender 5.2.2, the integrator file built from the film's scene files, a scene file's shot breakdown as clips (3 tasks)
2. **montage** — clip operations for the controllers, copy / paste of a stretch between script scene blocks, proxies for slow clips (3 tasks)
3. **actions** — the spike on action slots and caches, bake a capture to an action strip, bring an action or a cache from another scene file (3 tasks)

The controllers' side is epic `control-surface/editing-desk` (6 tasks); its
tasks 1–2 need nothing from this initiative and can start first.

An epic only merges up into `epics` once all its tasks are `-done` and the suite is green.
