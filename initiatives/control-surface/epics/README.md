# control-surface — epics (execution order)

1. **dj-tech** — DJ-Tech 4-Mix profile, layers, view and camera controls, then per-mode work (mode switching, Pose, Edit Mesh deck D) (60 tasks)
2. **multi-device** — several control surfaces at once; the Arduino Micro as the second device and the integration test with the 4-Mix; the M-VAVE SMC-PAD and VAVE6412 profiles; pinned targets, the SMC-PAD scene mapping, the VAVE6412 character engine, the viewport overlay and the floating windows, the Arduino encoder firmware (14 tasks; design: `multi-device/design-2026-11-28.md`)
3. **human** — Human Mode (planned, on hold): a control-surface mode offered only for the MPFB human (S3 PLAY), that shapes the character from its sheet: phenotype, sewing measures, then silhouette/biotype/body fat (4 tasks)

Order on 2026-11-29 (Rafael): dj-tech task 57 is postponed; multi-device
tasks 1, 2, 6, 10 and 13 first (a spike), then 57.

An epic only merges up into `epics` once all its tasks are `-done` and the suite is green.
