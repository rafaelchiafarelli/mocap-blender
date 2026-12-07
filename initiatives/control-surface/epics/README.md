# control-surface — epics (execution order)

1. **dj-tech** — DJ-Tech 4-Mix profile, layers, view and camera controls, then per-mode work (mode switching, Pose; task 60, Edit Mesh on deck D, superseded by epic direction) (60 tasks)
2. **multi-device** — several control surfaces at once; the Arduino Micro as the second device and the integration test with the 4-Mix; the M-VAVE SMC-PAD and VAVE6412 profiles; pinned targets, the SMC-PAD scene mapping, the VAVE6412 character engine, the viewport overlay and the floating windows, the Arduino encoder firmware (19 tasks; design: `multi-device/design-2026-11-28.md`)
3. **direction** — the controllers for staging and cutting: shots as markers bound to cameras, deck D of the 4-Mix as the cutting desk with the crossfader cut to the SMC-PAD's camera, the cut monitor, and the support windows of the SMC-PAD, SMC-Mixer, 4-Mix and Arduino (7 tasks; design: `direction/design-2026-12-06.md`)
4. **editing-desk** — the controllers for non-linear editing (initiative `editing`): deck D opens the cut monitor, D FILTER selects the camera and 1–4 are four cameras, S3 PLAY enters the editing mode, deck D on clips (integrator) and on action strips (scene files), and the IN / OUT / SYNC, RE / CUP / CUE decision (6 tasks; design: `../../editing/design-2026-12-07.md`)
5. **human** — Human Mode (planned, on hold): a control-surface mode offered only for the MPFB human (S3 PLAY), that shapes the character from its sheet: phenotype, sewing measures, then silhouette/biotype/body fat (4 tasks)

Order on 2026-11-29 (Rafael): dj-tech task 57 is postponed; multi-device
tasks 1, 2, 6, 10 and 13 first (a spike), then 57.

An epic only merges up into `epics` once all its tasks are `-done` and the suite is green.
